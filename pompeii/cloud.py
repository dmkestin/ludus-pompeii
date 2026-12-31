"""Optional OpenAI Responses client. A locked meter covers all in-flight requests."""
import http.client
import json
import re
import threading

import cloud_key

# Standard short-context USD per million tokens, 2026-12-31.
# https://developers.openai.com/api/docs/pricing
MODELS = {
    "gpt-6.1-terra": dict(label="GPT-6.1 Terra", input=1, output=5),
    "gpt-6.2-sol": dict(label="GPT-6.2 Sol", input=2, output=10),
    "gpt-6.3-astra": dict(label="GPT-6.3 Astra", input=8, output=40),
}
OUTPUT_LIMIT = 1024
DEFAULT_CENTS = 1000
BAD_LEDGER = "Cloud usage record unavailable. Restore cloud-usage.json before using OpenAI."
NO_KEY = "Open Set up OpenAI.cmd and save your key in Windows Credential Manager first."
CHECK_LIMIT = "Cloud paused before the next request. Review the shared limit and reserved costs."

# These rejections release the reservation even if the error body is unreadable.
REJECTIONS = {
    400: "Request rejected. Check the model and request settings.",
    401: "Authentication failed. Check the key's project and organization. The exact cause is unclear.",
    403: "Access denied. Check the project's permissions and model access.",
    404: "Model or endpoint unavailable. Check model access for this project.",
    429: "Usage blocked. Check API credits, spending limits and request limits.",
}

LIMIT_ERRORS = {
    "credit_balance_exhausted": "API credits exhausted. Check the organization's API billing.",
    "insufficient_quota": "API quota exhausted. Check billing and usage limits.",
    "organization_spend_limit_exceeded": "Organization spending limit reached. Check organization billing.",
    "project_spend_limit_exceeded": "Project spending limit reached. Check the project's limits.",
    "api_key_spend_limit_exceeded": "Monthly key limit reached. Check this key's spending limit.",
    "organization_usage_limit_exceeded": "Organization usage limit reached. Check organization limits.",
    "rate_limit_exceeded": "Too many requests or tokens. Wait before trying Step again.",
    "rate_limit_error": "Too many requests or tokens. Wait before trying Step again.",
}


def rejection_reason(status, error):
    # API messages can echo credentials and prompt content. Only return our own text.
    def field(name):
        value = error.get(name)
        return value.lower() if isinstance(value, str) else ""

    code, kind, message = field("code"), field("type"), field("message")
    tags = {code, kind}
    if status in (401, 403):
        if tags & {"ip_not_authorized", "ip_not_allowed"} or any(
                phrase in message for phrase in ("ip not authorized", "ip allowlist", "ip is not allowed",
                                                  "ip is not authorized", "ip address is not authorized")):
            return "Network address blocked. Check the project's allowed IP addresses or use an approved network."
        if tags & {"invalid_organization", "organization_not_found", "organization_deactivated"} or any(
                phrase in message for phrase in ("member of an organization", "organization membership",
                                                  "organization header", "no such organization")):
            return "Organization access failed. Check membership in the organization that owns the key."
        if tags & {"invalid_project", "project_not_found", "project_archived"} or "project membership" in message:
            return "Project access failed. Check that the key's project is active and you have access."
        if "missing scopes" in message or "insufficient permissions" in message or tags & {
                "missing_scope", "insufficient_scope", "insufficient_permissions"}:
            if "api.responses.write" in message:
                return "Missing api.responses.write. Check Responses → Write on the key and your project role."
            if "model.request" in message:
                return "Missing model.request. Check model request access on the key and your project role."
            return "Missing permission. Check Responses → Write on the key and your project role."
        if tags & {"expired_api_key", "api_key_expired"} or "api key has expired" in message:
            return "API key expired. Save a new project key with Set up OpenAI.cmd."
        if tags & {"revoked_api_key", "api_key_revoked"} or "api key has been revoked" in message:
            return "API key revoked. Save a new project key with Set up OpenAI.cmd."
        if tags & {"invalid_api_key", "incorrect_api_key"} or any(
                phrase in message for phrase in ("incorrect api key", "invalid api key")):
            return "OpenAI reports an invalid API key. Check its status before replacing it in Set up OpenAI.cmd."
        if "didn't provide an api key" in message or "missing bearer" in message or "missing_api_key" in tags:
            return "OpenAI did not receive the API key. Check Ludus setup and any network proxy."
        if "unsupported_country_region_territory" in tags:
            return "OpenAI reports that this region is unsupported. Check service availability."
    if status in (403, 404) and ("model_not_found" in tags or "access to model" in message):
        return "Model unavailable. Check whether the selected model is enabled for the key's project."
    if status == 429:
        return LIMIT_ERRORS.get(code, LIMIT_ERRORS.get(kind, REJECTIONS[status]))
    return REJECTIONS[status]


def rejection_message(reply):
    status = reply.status
    reason = REJECTIONS[status]
    try:
        data = json.loads(reply.read(16384))
        if isinstance(data, dict) and isinstance(data.get("error"), dict):
            reason = rejection_reason(status, data["error"])
    except (OSError, http.client.HTTPException, ValueError, TypeError, RecursionError):
        pass  # The HTTP status is still meaningful without a usable explanation.
    request_id = reply.getheader("x-request-id")
    if isinstance(request_id, str) and re.fullmatch(r"req_[0-9a-fA-F]{32}", request_id):
        reason += f" Request ID {request_id}"
    return f"OpenAI {status}. {reason}"


def payload(model, role, context, fields):
    return {
        "model": model, "store": False, "service_tier": "default",
        "reasoning": {"effort": "low"}, "max_output_tokens": OUTPUT_LIMIT,
        "instructions": role, "input": json.dumps(context, ensure_ascii=False),
        "text": {"format": {
            "type": "json_schema", "name": "fighter", "strict": True,
            "schema": {"type": "object", "properties": fields,
                       "required": list(fields), "additionalProperties": False},
        }},
    }


def parse_reply(response, fields, kind):
    try:
        if response["status"] != "completed":
            raise ValueError()
        texts = [item["text"] for msg in response["output"] if msg["type"] == "message"
                 for item in msg["content"] if item["type"] == "output_text"]
        if len(texts) != 1:
            raise ValueError()
        obj = json.loads(texts[0])
        if not isinstance(obj, dict) or set(obj) != set(fields):
            raise ValueError()
        for key, spec in fields.items():
            if not isinstance(obj[key], str) or ("enum" in spec and obj[key] not in spec["enum"]):
                raise ValueError()
        return obj
    except (ValueError, TypeError, KeyError, RecursionError):
        raise RuntimeError(f"OpenAI returned an incomplete {kind}. Usage counted. Retry manually.") from None


def cost(model, inputs, outputs):
    rates = MODELS[model]
    return inputs * rates["input"] + outputs * rates["output"]  # integer millionths of a dollar


def empty_row():
    return dict(requests=0, inputs=0, outputs=0, spent=0, held=0)


class Meter:
    """Reserve before sending. A failed turn, timeout or restart cannot roll spending back."""
    def __init__(self, folder, write, offline=False):
        self.path = folder / "cloud-usage.json"
        self.write = write
        self.offline = offline
        self.lock = threading.Lock()
        self.error = ""
        self.limit = DEFAULT_CENTS
        self.rows = {}
        if self.path.exists():
            try:
                data = json.loads(self.path.read_text(encoding="utf8"))
                if type(data["limit"]) is not int or not 1 <= data["limit"] <= 100000:
                    raise ValueError()
                for row in data["schools"].values():
                    if (set(row) != set(empty_row()) or
                            any(type(n) is not int or n < 0 for n in row.values())):
                        raise ValueError()
                self.limit, self.rows = data["limit"], data["schools"]
            except (OSError, ValueError, KeyError, AttributeError, TypeError):
                self.error = BAD_LEDGER

    def save(self, limit, rows):
        if self.error or (self.rows and not self.path.exists()):
            raise ValueError(BAD_LEDGER)
        self.write(self.path, {"limit": limit, "schools": rows})
        self.limit, self.rows = limit, rows

    def register(self, key):
        with self.lock:
            self.save(self.limit, {**self.rows, key: empty_row()})

    def info(self, key):
        with self.lock:
            return dict(models=MODELS, limit=self.limit, error=self.error, offline=self.offline,
                        school=self.rows.get(key, empty_row()),
                        spent=sum(r["spent"] for r in self.rows.values()),
                        held=sum(r["held"] for r in self.rows.values()))

    def credential(self):
        if self.offline:
            raise ValueError("Test schools cannot call OpenAI. Use Start Pompeii.cmd for cloud runs.")
        try:
            token = cloud_key.read()
        except (OSError, ValueError):
            raise ValueError("Windows Credential Manager unavailable. Check Set up OpenAI.cmd.") from None
        if not token:
            raise ValueError(NO_KEY)
        return token

    def authorize(self, key, limit):
        if type(limit) is not int or not 1 <= limit <= 100000:
            raise ValueError("Choose a shared limit from $0.01 to $1,000.")
        if self.error or key not in self.rows:
            raise ValueError(BAD_LEDGER)
        self.credential()
        with self.lock:
            self.save(limit, self.rows)

    def adjust(self, key, **changes):
        with self.lock:
            row = self.rows[key].copy()
            for name, delta in changes.items():
                row[name] += delta
            if changes.get("held", 0) > 0:
                total = sum(r["spent"] + r["held"] for r in self.rows.values())
                if total + changes["held"] > self.limit * 10000:
                    raise RuntimeError(CHECK_LIMIT)
            self.save(self.limit, {**self.rows, key: row})

    def ask(self, key, model, role, context, fields, kind="choice"):
        token = self.credential()
        body = json.dumps(payload(model, role, context, fields), ensure_ascii=False).encode()
        if len(body) > 64000:
            raise RuntimeError("Fighter prompt too long. No request sent.")
        # Conservative byte allowance for input + framing, and all output including reasoning.
        reserve = cost(model, len(body) + 2048, OUTPUT_LIMIT)
        self.adjust(key, requests=1, held=reserve)
        conn = http.client.HTTPSConnection("api.openai.com", timeout=120)
        try:
            conn.request("POST", "/v1/responses", body,
                         {"Authorization": "Bearer " + token, "Content-Type": "application/json"})
            reply = conn.getresponse()
            if reply.status in REJECTIONS:
                self.adjust(key, held=-reserve)
                raise RuntimeError(rejection_message(reply))
            if reply.status != 200:
                raise ValueError()
            response = json.loads(reply.read(262144))
            usage = response["usage"]
            inputs, outputs = usage["input_tokens"], usage["output_tokens"]
            if any(type(n) is not int or n < 0 for n in (inputs, outputs)):
                raise ValueError()
        except (OSError, http.client.HTTPException, ValueError, TypeError, KeyError, RecursionError):
            raise RuntimeError("OpenAI usage uncertain. Cost reserved. Check billing before retrying.") from None
        finally:
            conn.close()
        spent = cost(model, inputs, outputs)
        self.adjust(key, held=-reserve, spent=spent, inputs=inputs, outputs=outputs)
        if spent > reserve:
            raise RuntimeError("Usage exceeded the estimate. Check billing before continuing.")
        return parse_reply(response, fields, kind)
