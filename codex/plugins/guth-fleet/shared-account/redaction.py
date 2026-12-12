"""Secret redaction for Stan's work book (Claude Code and Codex hooks share this one module).

Contract: Stan/working/2026-11-23-grounding/BOOK_FORMAT.md (rule) and REDACTION_SHAPES.md (every shape
with an example). The app's JavaScript port (runner/lib/work-book.mjs) must match the same shape list.

  redact(text)            every step, in order, on the text as written
  redact_clipped(text, n) the same on at most n characters; when the text was longer, the last
                          (possibly cut) token is dropped, so half a secret never survives a cut

Design rules:
- Key names stay readable and only the value goes: `api_key=[REDACTED]`, `Authorization: [REDACTED]`.
  Bare credential shapes (sk-..., ghp_..., JWTs, key blocks) are replaced whole.
- Idempotent: a value that is exactly `[REDACTED]` (followed by a space, punctuation or the end) is left
  alone, so the catch-up can redact again. `[REDACTED]Zq9...` is not shielded.
- Named shapes first, then a catch-all for random-looking tokens no pattern names (with exclusions for
  hashes, UUIDs, timestamps, versions, paths, image data and known safe id shapes).
- Linear-ish time: every pattern starts only where a run of its own characters starts (a lookbehind),
  quantifiers that could rescan are bounded or possessive, and callers cap the input first.
"""
from __future__ import annotations

import math
import re

R = "[REDACTED]"
# Already redacted: exactly the marker, then a space, punctuation, a closing bracket or quote, or the end.
_NOT_DONE = r"""(?!\[REDACTED\](?=[\s,;}\])"'`]|$))"""
# A header value counts as done only when a quote, or nothing but closing punctuation, follows it on its line.
_NOT_DONE_LINE = r"""(?!\[REDACTED\](?=["'`]|[}\]),;]*+(?:[\r\n]|$)))"""

# Secret words a key or flag name may end in (or contain, for key=value). "tokens" alone is the usual
# LLM counter (max_tokens: 100), so it is not a secret key; "author", "tokenizer" do not match because a
# suffix must start with a separator, a capital or a digit.
_WORD = (r"(?:authorization|passphrase|passwords?|passwd|pwd|secrets?|credentials?|api[_\-]?keys?|apikey"
         r"|access[_\-]?keys?|private[_\-]?keys?|token(?!s(?![A-Za-z0-9]))|auth)")
# A key suffix segment that makes the pair harmless (token_count: 5, token_file: path).
_DENY = (r"(?:counts?|limits?|files?|paths?|type|usage|budget|size|length|len|url|uri|endpoint|expiry"
         r"|expires(?:_in)?|ttl|max|min|names?|ids?)(?![A-Za-z0-9])")
# The harmless list applies after a separator and at a camelCase capital (apiKeyName, SharedAccessKeyName).
_SUFFIX = r"(?:(?:[_.\-]|(?-i:(?=[A-Z0-9])))(?!" + _DENY + r")[A-Za-z0-9_.\-]{0,80}+)?(?![A-Za-z0-9_.\-])"
# A name that ENDS in a whole-word "key"/"keys"/"pass" component: GENERIC_SERVICE_ROLE_KEY, x-functions-key,
# AccountKey, SharedAccessKey, DB_PASS. "monkey", "keyboard", "key_name", "bypass" do not match.
_KEY_END = r"(?:(?<=[A-Za-z0-9])[_.\-](?:keys?|pass)|(?<=[a-z0-9])(?-i:Keys?|Pass))(?![A-Za-z0-9_.\-])"
_WRAP = r"""[\\"'`*]{0,4}"""
_SEP = r"\s*+(?>:=|=>|[:=])\s*+"  # atomic: a value already [REDACTED] is never re-split
# Simple strings for list and object bodies (no escapes, so an unclosed quote costs one scan only).
_STR = r"""(?:"[^"]*+"|'[^']*+')"""
_LIST = (r"""\[(?:[^\[\]"']++|""" + _STR + r"""|\[(?:[^\[\]"']++|""" + _STR + r"""|["'])*+(?:\]|$)|["'])*+(?:\]|$)""")
_OBJ = (r"""\{(?:[^{}"']++|""" + _STR + r"""|\{(?:[^{}"']++|""" + _STR + r"""|["'])*+(?:\}|$)|["'])*+(?:\}|$)""")
# A value: a JSON or YAML flow list / object (every element, across lines); double-quoted (JSON escapes and
# \"escaped\" quotes allowed, across lines), single-quoted, backticked, each also when the closing quote
# is missing (cut text), plus whatever is glued to its end; or a bare run of non-space characters (so
# , ; & and quotes inside it go too).
_QUOTED = (r"""(?:\\?"(?:[^"\\]|\\.)*?(?:\\?"|$)|'[^']*+(?:'|$)|`[^`]*+(?:`|$))[^\s,;}\])]*+""")
_GLUE = r"[^\s,;}\])]*+"  # whatever is glued to the end of a list, object or quoted value
_VALUE = (_NOT_DONE + r"(?:(?!\[REDACTED\])" + _LIST + _GLUE + r"|" + _OBJ + _GLUE + r"|" + _QUOTED
          + r"|\S+)")
# Header values run to the closing quote or the end of the line: the scheme and the credential both go.
_LINE_VALUE = _NOT_DONE_LINE + r"(?:" + _QUOTED + r"""|[^"'\r\n]+)"""
# The full secret key name from its start (for YAML blocks): any prefix, then a secret word or a key end.
_NAME = r"""["']?[A-Za-z0-9_.\-]{0,80}?(?:""" + _WORD + _SUFFIX + r"|" + _KEY_END + r""")["']?"""


def _bearer(m: re.Match) -> str:
    tok = m.group(3)
    # "basic structure" is prose; a real credential has a digit, a capital or a symbol, or is long.
    if re.search(r"[^a-z]", tok) or len(tok) >= 20:
        return m.group(1) + m.group(2) + R
    return m.group(0)


# A value after a name ending in key/pass stays when it is a short plain word or a small number
# (primary_key: id, sort_key: created_at, first_pass: done, retry_key=3).
_PLAIN_KEY = re.compile(r"[A-Za-z][A-Za-z_.\-]{0,23}|\d{1,6}")
_PLAIN_PASS = re.compile(r"(?i)\d{1,4}|true|false|yes|no|on|off|null|none|ok|done|passed|failed|skipped")


def _key_end(m: re.Match) -> str:
    name, value = m.group(1), m.group(2)
    core = value.strip("\"'`")
    if re.fullmatch(r"(?:env|file|fd):\S+|stdin", core):  # openssl -pass env:NAME names a place, not the secret
        return m.group(0)
    plain = _PLAIN_PASS if re.search(r"(?i)pass\W*$", name.rstrip(" \t:=>\"'`*\\")) else _PLAIN_KEY
    if plain.fullmatch(core):
        return m.group(0)
    return name + R


def _url_slash(m: re.Match) -> str:
    # scheme://user:pa/ss@host: only when the credential holds / ? or #, and is not host:port/path@x.
    cred = m.group(2)
    if not re.search(r"[/?#]", cred) or re.match(r"[^:]*:\d*[/?#]", cred):
        return m.group(0)
    return m.group(1) + R + "@"


def _url_auth(m: re.Match) -> str:
    # Everything between // and the LAST @ of the host part is the credential.
    cred = m.group(2)[:-1]
    if not cred or cred == R:
        return m.group(0)
    if ":" not in cred and re.fullmatch(r"[a-z][a-z._\-]{0,31}", cred):
        return m.group(0)  # a plain user name with no password: ssh://git@github.com
    return m.group(1) + R + "@"


# (name, pattern, replacement). Order matters: key blocks, YAML blocks, headers and URLs first, then
# command-line tools, key=value and flags, then bare token shapes, then the catch-all. An entry whose
# pattern is None is a step written as code (see _STEPS); run any entry with step().
PATTERNS = [
    ("private_key_block",
     re.compile(r"-----BEGIN [^\r\n\-]{0,60}?PRIVATE KEY[^\r\n\-]{0,20}-----[\s\S]*?"
                r"(?:-----END [^\r\n\-]{0,60}?PRIVATE KEY[^\r\n\-]{0,20}-----|$)"), R),
    ("putty_private_lines", re.compile(r"(?<![A-Za-z0-9_\-])(Private-Lines:)[ \t]*+\d++(?:\r?\n[A-Za-z0-9+/=]{1,200}+)*+"),
     r"\1 " + R),
    # password: |  (block scalar) or  api_keys:  with nothing after it, followed by more-indented lines or
    # "- " list items: every following line that belongs to the block goes. See _yaml_blocks.
    ("yaml_block", None, None),
    ("auth_header",
     re.compile(r"(?i)((?:proxy-)?authorization|(?:set-)?cookie)(" + _WRAP + _SEP + r")" + _LINE_VALUE),
     r"\1\2" + R),
    ("url_userinfo_slash",
     re.compile(r"""(?i)(?<![A-Za-z0-9+.\-])([a-z][a-z0-9+.\-]{0,30}://)([^\s/?#@"'<>`:]*+:[^\s@"'<>`]{0,256}+)@(?=[A-Za-z0-9\[])"""),
     _url_slash),
    ("url_userinfo",
     re.compile(r"""(?i)(?<![A-Za-z0-9+.\-])([a-z][a-z0-9+.\-]{0,30}://)((?:[^\s/?#"'<>`@]*+@)++)"""), _url_auth),
    ("url_query",
     re.compile(r"(?i)([?&;](?:[A-Za-z0-9_.\-]{0,40}?(?:token|key|secret|password|passwd|pwd|sig|signature"
                r"|auth|credential)))=" + _NOT_DONE + r"""[^&#\s"'<>]+"""),
     r"\1=" + R),
    ("slack_webhook", re.compile(r"(?i)(hooks\.slack\.com/(?:services|workflows|triggers)/)[A-Za-z0-9_/\-]++"), r"\1" + R),
    ("discord_webhook", re.compile(r"(?i)(discord(?:app)?\.com/api/webhooks/\d++/)[A-Za-z0-9_\-]++"), r"\1" + R),
    ("telegram_bot", re.compile(r"(?<![A-Za-z0-9_\-])(bot)?\d{6,12}:[A-Za-z0-9_\-]{30,}+"), lambda m: (m.group(1) or "") + R),
    # curl -u user:pass / --user=user:pass. The user part is a user name (so `date -u +%Y-%m-%dT%H:%M` stays).
    ("curl_user", re.compile(r"""(?<![A-Za-z0-9_\-])(-u|--user)(=|\s++)"""
                             r"""(?:"[A-Za-z0-9._@\-]*:[^"\r\n]*"|'[A-Za-z0-9._@\-]*:[^'\r\n]*'|[A-Za-z0-9._@\-]+:\S+)"""),
     r"\1\2" + R),
    ("tool_flags", None, None),  # tool-scoped short password flags (docker login -p, mysql -pX, ...): see _tool_flags
    # openssl -passin/-passout/-pass pass:VALUE (env: and file: name a place, not the secret; they stay).
    ("openssl_pass", re.compile(r"(?i)(?<![A-Za-z0-9_\-])(-pass(?:in|out|word)?|-passphrase)(=|\s++)pass:" + _VALUE),
     r"\1\2pass:" + R),
    ("key_value", re.compile(r"(?i)(" + _WORD + _SUFFIX + _WRAP + _SEP + r")" + _VALUE), r"\1" + R),
    ("key_end_value", re.compile(r"(?i)(?<![A-Za-z0-9_.\-])([A-Za-z0-9_.\-]{0,80}?" + _KEY_END + _WRAP + _SEP + r")("
                                 + _VALUE + r")"), _key_end),
    ("flag", re.compile(r"(?i)(?<![A-Za-z0-9_\-])(--?[A-Za-z0-9_\-]{0,60}?" + _WORD + r")(=|\s++)" + _VALUE),
     r"\1\2" + R),
    # --pass VALUE, --db-pass VALUE, --account-key VALUE (a key value that is a plain word or number stays).
    ("flag_key_end", re.compile(r"(?i)(?<![A-Za-z0-9_\-])(--?(?:[A-Za-z0-9_\-]{0,60}?[_\-](?:key|pass)|pass)(?:=|\s++))"
                                r"(" + _VALUE + r")"), _key_end),
    ("bearer_basic", re.compile(r"(?i)(?<![A-Za-z0-9_\-])(bearer|basic)(\s+)(?!(?:bearer|basic)\s)([A-Za-z0-9._~+/=\-]{6,}+)"),
     _bearer),
    ("twilio_pair", re.compile(r"(?<![A-Za-z0-9])(?:AC|SK)[0-9a-fA-F]{32}:[A-Za-z0-9]{32,}+"), R),
    ("twilio_sk", re.compile(r"(?<![A-Za-z0-9])SK[0-9a-fA-F]{32}(?![A-Za-z0-9])"), R),
    ("openai_anthropic_sk", re.compile(r"(?<![A-Za-z0-9_\-])sk-[A-Za-z0-9_\-]{12,}+"), R),
    ("stripe", re.compile(r"(?<![A-Za-z0-9_])(?:sk|rk)_(?:live|test)_[A-Za-z0-9]{10,}+"), R),
    ("stripe_webhook", re.compile(r"(?<![A-Za-z0-9_])whsec_[A-Za-z0-9]{16,}+"), R),
    ("underscore_sk", re.compile(r"(?<![A-Za-z0-9_])sk_[A-Za-z0-9]{32,}+"), R),  # ElevenLabs and similar
    ("google_api", re.compile(r"(?<![A-Za-z0-9_\-])AIza[0-9A-Za-z_\-]{20,}+"), R),
    ("google_oauth_secret", re.compile(r"(?<![A-Za-z0-9_\-])GOCSPX-[A-Za-z0-9_\-]{20,}+"), R),
    ("google_access", re.compile(r"(?<![A-Za-z0-9_\-])ya29\.[A-Za-z0-9_\-]{20,}+"), R),
    ("google_refresh", re.compile(r"(?<![A-Za-z0-9_\-])1//0[A-Za-z0-9_\-]{30,}+"), R),
    ("meta", re.compile(r"(?<![A-Za-z0-9_\-])EAA[A-Za-z0-9]{30,}+"), R),
    ("gitlab_pat", re.compile(r"(?<![A-Za-z0-9_\-])glpat-[A-Za-z0-9_\-]{16,}+"), R),
    ("npm", re.compile(r"(?<![A-Za-z0-9_])npm_[A-Za-z0-9]{20,}+"), R),
    ("github_pat", re.compile(r"(?<![A-Za-z0-9_])github_pat_[A-Za-z0-9_]{20,}+"), R),
    ("github", re.compile(r"(?<![A-Za-z0-9_])gh[pousr]_[A-Za-z0-9]{20,}+"), R),
    ("huggingface", re.compile(r"(?<![A-Za-z0-9_])hf_[A-Za-z0-9]{20,}+"), R),
    ("cloudflare", re.compile(r"(?<![A-Za-z0-9_])cf(?:ut|at|k)_[A-Za-z0-9]{32,}+"), R),
    ("sendgrid", re.compile(r"(?<![A-Za-z0-9_\-])SG\.[A-Za-z0-9_\-]{16,}+\.[A-Za-z0-9_\-]{16,}+"), R),
    ("slack", re.compile(r"(?<![A-Za-z0-9_\-])(?:xox[abposre]-[A-Za-z0-9\-]{10,}+|xapp-\d-[A-Za-z0-9\-]{10,}+)"), R),
    ("vault", re.compile(r"(?<![A-Za-z0-9_\-])hv[sbr]\.[A-Za-z0-9_\-]{20,}+"), R),
    ("groq", re.compile(r"(?<![A-Za-z0-9_])gsk_[A-Za-z0-9]{20,}+"), R),
    ("shopify", re.compile(r"(?<![A-Za-z0-9_])shp(?:at|ss|ca|pa)_[A-Za-z0-9]{20,}+"), R),
    ("pypi", re.compile(r"(?<![A-Za-z0-9_\-])pypi-AgE[A-Za-z0-9_\-]{20,}+"), R),
    ("digitalocean", re.compile(r"(?<![A-Za-z0-9_])do[por]_v1_[A-Za-z0-9]{20,}+"), R),
    ("notion", re.compile(r"(?<![A-Za-z0-9_])(?:secret_[A-Za-z0-9]{32,}+|ntn_[A-Za-z0-9]{30,}+)"), R),
    ("other_prefixed", re.compile(r"(?<![A-Za-z0-9_\-])(?:lin_api_[A-Za-z0-9]{30,}+|xai-[A-Za-z0-9]{30,}+"
                                  r"|glsa_[A-Za-z0-9_]{30,}+)"), R),
    ("age_secret_key", re.compile(r"(?<![A-Za-z0-9_\-])AGE-SECRET-KEY-1[0-9A-Z]{50,}+"), R),
    ("openssh_key_body", re.compile(r"(?<![A-Za-z0-9+/])b3BlbnNzaC1rZXktdjE[A-Za-z0-9+/=]*+"), R),
    ("azure_storage_key", re.compile(r"(?<![A-Za-z0-9+/\-])[A-Za-z0-9+/]{86}==(?![A-Za-z0-9+/=])"), R),
    ("aws_key_id", re.compile(r"(?<![A-Za-z0-9])(?:AKIA|ASIA)[0-9A-Z]{16}(?![0-9A-Za-z])"), R),
    ("jwt", re.compile(r"(?<![A-Za-z0-9_\-])eyJ[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{10,}(?:\.[A-Za-z0-9_\-]{5,})?"), R),
    ("catch_all", None, None),  # random-looking tokens no pattern names: see _catch_all
]

# --- tool-scoped short password flags ------------------------------------------------------------------
# One shell command at a time (split at newlines, ; | &, quotes kept whole). A rule applies only after its
# tool name in the same command, so `mkdir -p dir`, `ssh -p 22`, `cp -p`, `docker run -p 80:80` stay.
_SEGMENT = re.compile(r"""(?:[^\r\n;|&"']++|"[^"\r\n]*+"?|'[^'\r\n]*+'?)++""")
_TOOL_AT = r"""(?i)(?:^|(?<=[\s/\\"'(=:`]))(?:{names})(?:\.exe)?(?=\s)"""
_DASH_P = re.compile(r"(?<!\S)(-p)((?:=|\s++)?)(?!-)(?!\s)" + _VALUE)
_TOOLS = [
    # docker login -p X (only with "login": docker run -p is a port)
    (re.compile(_TOOL_AT.format(names="docker|podman|nerdctl|buildah|skopeo|oras|helm|crane|regctl")),
     re.compile(r"(?i)(?<!\S)login(?!\S)"), _DASH_P),
    # mysql -pX / -p X (spaced -p X is a database name to mysql, but redacting it is the safe side)
    (re.compile(_TOOL_AT.format(names=r"mysql|mysqldump|mysqladmin|mysqlimport|mysqlshow|mysqlcheck|mysqlpump|mysqlsh"
                                      r"|mariadb|mariadb-dump|mariadb-admin|mariadb-import|mariadb-check")), None, _DASH_P),
    (re.compile(_TOOL_AT.format(names="sshpass")), None, _DASH_P),
    # redis-cli -a X
    (re.compile(_TOOL_AT.format(names="redis-cli|keydb-cli|valkey-cli")), None,
     re.compile(r"(?<!\S)(-a)(\s++)(?!-)" + _VALUE)),
    # smbclient -U user%pass (the user stays)
    (re.compile(_TOOL_AT.format(names="smbclient|rpcclient|smbmap|smbcacls|smbget|net|mount\\.cifs")), None,
     re.compile(r"(?<!\S)(-U|--user(?:name)?)((?:=|\s*+)[^\s%]*+%)" + _NOT_DONE + r"\S+")),
    # lftp -u user,pass (the user stays)
    (re.compile(_TOOL_AT.format(names="lftp")), None,
     re.compile(r"(?<!\S)(-u)(\s++[^\s,]*+,)" + _NOT_DONE + r"\S+")),
]
_TOOL_HINT = re.compile(r"(?i)docker|podman|nerdctl|buildah|skopeo|oras|helm|crane|regctl|mysql|mariadb|sshpass"
                        r"|redis-cli|keydb-cli|valkey-cli|smb|rpcclient|net|cifs|lftp")


def _segment(m: re.Match) -> str:
    seg = m.group(0)
    if not _TOOL_HINT.search(seg):
        return seg
    for tool, need, flag in _TOOLS:
        t = tool.search(seg)
        if not t:
            continue
        head, tail = seg[:t.end()], seg[t.end():]
        if need is not None and not need.search(tail):
            continue
        seg = head + flag.sub(lambda f: f.group(1) + f.group(2) + R, tail)
    return seg


def _tool_flags(s: str) -> str:
    return _SEGMENT.sub(_segment, s)


# --- YAML blocks after a secret key ---------------------------------------------------------------------
# A secret key with nothing after its colon but a block-scalar header (| > |- >+ ...) or a comment, at the end
# of a line. The block is every following line indented deeper than that line, plus "- " items at the same
# indent (blank lines inside the block go too). One pass over the text: each line is looked at once.
_YAML_KEY = re.compile(r"""(?i)(["']?(?<![A-Za-z0-9_.\-])[A-Za-z0-9_.\-]{0,80}?(?:""" + _WORD + _SUFFIX + r"|" + _KEY_END
                       + r""")["']?[ \t]*+:)[ \t]*+([|>][+\-0-9]{0,2}+[ \t]*+)?(?:#[^\r\n]*+)?(?=\r?\n)""")


_LEAD = re.compile(r"[ \t]*+")


def _indent(line: str) -> int:
    return len(line) - len(line.lstrip(" \t"))


def _yaml_blocks(s: str) -> str:
    out, pos = [], 0
    for m in _YAML_KEY.finditer(s):
        if m.start() < pos:
            continue
        line_start = s.rfind("\n", 0, m.start()) + 1
        base = _LEAD.match(s, line_start).end() - line_start  # the indent of the key's line
        k, end, scalar, block = m.end(), None, bool(m.group(2)), None
        while k < len(s):
            k += 2 if s.startswith("\r\n", k) else 1  # step over the newline
            nl = s.find("\n", k)
            stop = len(s) if nl < 0 else nl
            line = s[k:stop].rstrip("\r")
            if line.strip() == "":
                k = stop
                continue  # a blank line belongs to the block only if a block line follows
            ind = _indent(line)
            if scalar and block is not None:
                ok = ind >= block  # a block scalar runs while lines keep its first line's indent
            else:
                # After a | or > header, a first line at the key's own indent still counts (safe side; invalid
                # YAML) unless that indent is 0.
                ok = ind > base or (ind == base and (line.lstrip().startswith("- ") or (scalar and ind > 0)))
                block = ind if ok else block
            if ok:
                end = k = stop
                continue
            break
        if end is None:
            continue
        out.append(s[pos:m.start()] + m.group(1) + " " + R)
        pos = end
    return "".join(out) + s[pos:]


# --- catch-all for random-looking tokens ----------------------------------------------------------------
_CAND = re.compile(r"(?<![A-Za-z0-9_\-+/=.])[A-Za-z0-9_\-+/=.]{24,}+")
CATCH_MIN = 24          # token length that is considered at all
WORDY_MAX = 0.6         # a token whose letters are this much word-like is a name, not a secret
ENTROPY_MIN = 3.9       # bits per character (Shannon) that alone marks a non-word token as random ...
ENTROPY_SHARE = 0.85    # ... or this share of log2(length), whichever is lower (two-class tokens)
# Whole tokens that are clearly something else.
_SAFE_WHOLE = re.compile(
    r"(?:srvtoolu|toolu|msg|req|call|resp|chatcmpl|file|batch|thread|asst|run|wf|agent|local|session|evt|ev)"
    r"[_\-][A-Za-z0-9_\-]{8,}"                                    # Anthropic/OpenAI/Claude Code ids
    r"|(?:iVBORw0KGgo|/9j/|R0lGOD|UklGR|PHN2Zy|Qk[0-9A-Za-z]{2}AAAA)[A-Za-z0-9+/=]*"  # base64 image data
    r"|[0-9a-fA-F]{7,40}|[0-9a-fA-F]{64}"                           # git ids, hashes
    r"|sha(?:1|256|384|512)[\-:=][0-9a-fA-F]{40,128}|sha(?:256|384|512)-[A-Za-z0-9+/]{40,}={0,2}")  # digests, SRI
# Pieces removed before judging what is left: UUIDs, hex ids, dates and timestamps, version strings.
_SAFE_PART = re.compile(
    r"(?<![A-Za-z0-9])[0-9a-fA-F]{8}(?:-[0-9a-fA-F]{1,12}){1,4}(?![A-Za-z0-9])"  # UUIDs, also cut short
    r"|(?<![A-Za-z0-9])[0-9a-fA-F]{7,64}(?![A-Za-z0-9])"
    r"|(?<![0-9])(?:19|20)\d\d-?[01]\d-?[0-3]\d(?:T[0-2]\d[-:]?[0-5]\d(?:[-:]?[0-5]\d(?:\.\d{1,9})?)?Z?)?"
    r"|(?<![A-Za-z0-9])v?\d{1,4}(?:\.\d{1,6}){1,3}(?:-[A-Za-z0-9.]{1,20})?(?![A-Za-z0-9])"
    r"|(?<![A-Za-z0-9])[vVrR]\d{1,4}(?![A-Za-z0-9])")  # v72, r3 (versions, rounds)
_PARTS = re.compile(r"[A-Z]?[a-z]+|[A-Z]+(?![a-z])|\d+")
_VOWEL = re.compile(r"[aeiouy]", re.I)
_CONS5 = re.compile(r"[b-df-hj-np-tv-xz]{5}", re.I)
_TRIPLE = re.compile(r"(.)\1\1")
_ABBR = frozenset("mcp ccd mgmt cfg src pkg npm sdk cmd ctx tmp msg msgs jpg png svg pdf dll xml html css std rpc url "
                  "http https ssh ttl sql pwsh gpt tts stt llm mlx gpu cpu ffmpeg hwnd lfs rgb dns tcp udp sms crm "
                  "kv db js ts py md txt csv tsv yml whl ps psm lnk tgz bz xz zst gz "
                  # common two-letter words in names (suite-v72-on-v71.txt)
                  "on to in of it is at by as or an no up go we do if id ok ui io os vm ci qa pr".split())


def entropy(s: str) -> float:
    n = len(s)
    if not n:
        return 0.0
    counts: dict[str, int] = {}
    for ch in s:
        counts[ch] = counts.get(ch, 0) + 1
    return -sum(c / n * math.log2(c / n) for c in counts.values())


def wordiness(s: str) -> float:
    """Share of the letters that sit in word-like parts: 4+ letters with a vowel, no run of 5 consonants and
    no letter three times in a row (3-letter parts count half, since random text makes many), or a common
    vowel-less abbreviation (mcp, cfg, src, npm, ...). Digits are neutral."""
    letters = good = 0.0
    for p in _PARTS.findall(s):
        if p.isdigit():
            continue
        letters += len(p)
        low = p.lower()
        if low in _ABBR:
            good += len(p)  # (two-letter parts count only from this list)
        elif len(p) >= 3 and _VOWEL.search(p) and not _CONS5.search(p) and not _TRIPLE.search(low):
            good += len(p) if len(p) >= 4 else len(p) / 2
    return good / letters if letters else 1.0


def looks_random(piece: str) -> bool:
    """A piece of a token (no '/'), judged after the safe sub-shapes are taken out."""
    if len(piece) < CATCH_MIN or _SAFE_WHOLE.fullmatch(piece):
        return False
    rest = _SAFE_PART.sub(" ", piece)
    core = re.sub(r"[^A-Za-z0-9]", "", rest)
    if len(core) < 16:
        return False
    if wordiness(rest) >= WORDY_MAX:
        return False
    classes = sum(bool(re.search(p, rest)) for p in (r"[a-z]", r"[A-Z]", r"[0-9]", r"[_\-+=.]"))
    if classes >= 3:
        return True
    flat = rest.replace(" ", "")
    # Entropy grows with length; random text over n characters gets close to log2(n).
    return entropy(flat) >= min(ENTROPY_MIN, ENTROPY_SHARE * math.log2(len(flat)))


def _judge(m: re.Match) -> str:
    tok = m.group(0)
    if _SAFE_WHOLE.fullmatch(tok):
        return tok
    # Base64 (has + or = padding): judged whole, so its '/' does not split it into short harmless pieces.
    # A file extension glued to its end (a secret used as a file name) is kept.
    if "/" in tok and ("+" in tok or re.search(r"=(?:=|$)", tok)):
        ext = re.search(r"\.[A-Za-z0-9]{1,5}$", tok)
        body = tok[:ext.start()] if ext else tok
        if looks_random(body.replace("/", "")):
            return R + (ext.group(0) if ext else "")
    # A token with '/' whose segments are none of them word-like (base64 without + or =): judged whole.
    if "/" in tok:
        segs = [x for x in tok.split("/") if x]
        if segs and not any(len(x) >= 3 and wordiness(_SAFE_PART.sub(" ", x)) >= WORDY_MAX for x in segs):
            if looks_random(" ".join(_SAFE_PART.sub(" ", x) for x in segs)):
                return R
    # name=value inside one token (FOO=Zq9...): judge each side; a path: judge each segment.
    out = []
    for piece in re.split(r"(/|=(?!=*$))", tok):
        out.append(R if piece not in ("/", "=") and looks_random(piece) else piece)
    return "".join(out)


def _catch_all(s: str) -> str:
    return _CAND.sub(_judge, s)


_STEPS = {"yaml_block": _yaml_blocks, "tool_flags": _tool_flags, "catch_all": _catch_all}


def step(name, pattern, repl, s: str) -> str:
    """Run one entry of PATTERNS on s."""
    if pattern is None:
        return _STEPS[name](s)
    return pattern.sub(repl, s)


def redact(s, catch_all: bool = True) -> str:
    s = str(s)
    for name, p, repl in PATTERNS:
        if name == "catch_all" and not catch_all:
            continue
        s = step(name, p, repl, s)
    return s


def redact_clipped(s, limit: int) -> str:
    """Redact at most `limit` characters. A longer text is cut first; the last token of the cut text is
    then dropped, because a secret cut in half may no longer match its shape."""
    s = str(s)
    if len(s) <= limit:
        return redact(s)
    out = redact(s[:limit])
    cut = max(out.rfind(" "), out.rfind("\n"), out.rfind("\t"), out.rfind("\r"))
    return (out[:cut].rstrip() if cut > 0 else "") + " …"
