---
title: "File Upload Vulnerabilities"
source: "PortSwigger"
url: "https://portswigger.net/web-security/file-upload"
tags: [file-upload, rce, web, validation-bypass, xss, xxe, race-condition]
vuln_type: "file upload vulnerability"
severity: "high"
content_type: "reference"
technology: "general"
cwe_id: "CWE-434"
date_added: "2026-08-21"
---


## Definition
A file upload vulnerability exists when a server accepts user-supplied
files without adequately checking their name, type, content, or size.
Even a simple, seemingly harmless upload feature (like a profile picture
field) can become a route to uploading dangerous files if these checks
are missing or flawed. In some cases just the act of uploading causes
harm; in others, the attacker needs a follow-up request to trigger the
file's execution.

## How web servers handle requests for static files
Servers determine a requested file's type from its extension, mapping it
to a MIME type via a preconfigured list. Non-executable files (images,
static HTML) get served as-is. Executable file types (like PHP) only run
if the server is specifically configured to execute that type — otherwise
you typically get an error, though misconfigured servers sometimes leak
the raw source as plain text instead, which is itself an information
disclosure risk. The `Content-Type` response header is a useful clue to
how the server classified the file it served.

## Impact
Impact depends on two variables: which aspect of the file wasn't properly
checked (type, name, content, size), and what constraints apply after a
successful upload. Worst case: the server both fails to validate file
type and is configured to execute that type, letting an attacker deploy
a full web shell for remote code execution. If the filename itself isn't
validated, an attacker may overwrite existing critical files, and if
combined with a directory traversal flaw, upload to unintended locations
entirely. If file size isn't bounded, repeated large uploads can exhaust
disk space as a denial-of-service vector.

## Root Cause
File upload vulnerabilities are caused primarily by flawed or bypassable 
file validation, not usually by a complete absence of validation. Most 
sites do attempt some checks, but those checks are frequently either 
fundamentally flawed or trivially bypassable: blacklists miss obscure 
executable extensions, checks trust client-controllable values instead 
of verifying real file properties, and validation logic is applied 
inconsistently across different servers and directories in the same infrastructure.

## Attack Vectors: Standard upload forms (multipart/form-data)
Ordinary upload fields send data as a `multipart/form-data` POST request,
where each form field — including the file itself — is a separate part
with its own headers (`Content-Disposition`, sometimes its own
`Content-Type`). This structure is what validation logic inspects, and
also what an attacker manipulates using an intercepting proxy.

## Attack Vectors: Uploading files using PUT
Some servers accept file uploads via HTTP `PUT` requests even when no
visible upload form exists in the UI. Sending `OPTIONS` requests to
endpoints can reveal whether `PUT` is supported, opening an upload path
an attacker might otherwise miss.


## Exploitation: Full RCE path — deploying a web shell
Worst case: the server accepts server-side script files (PHP/Java/
Python/etc.) and is configured to execute them. Uploading a small script
gives an attacker a web shell — a script that runs arbitrary commands via
HTTP requests to it — effectively handing over full control of the
server: reading/writing arbitrary files, exfiltrating data, and using the
compromised server as a pivot point into other systems.

## Exploitation: Without RCE — client-side script upload
Even where server-side execution isn't possible, uploading HTML or SVG
files can allow embedding `<script>` content for a stored XSS attack —
if another user later views the uploaded file, their browser executes
it. This only works when the uploaded file is served from the same
origin as the vulnerable application, due to same-origin policy.

## Exploitation: Without RCE — parsing vulnerabilities
If server-side execution and client-side script injection both fail,
another avenue is exploiting how the server *parses* the uploaded file
format itself — for example, XML-based document formats (like certain
Office file types) being vulnerable to XXE injection during parsing.

## Flawed file type validation
Some servers validate only the client-supplied `Content-Type` value on
the file's form part — a value fully controlled by the attacker and
trivially altered with an intercepting proxy, making this check
essentially meaningless on its own.

### Preventing file execution in accessible directories
As a second layer of defense even after a bad file slips through,
servers are usually configured to only execute specific file types in
specific directories. Upload directories tend to have stricter execution
controls than other server locations — so if an attacker can get a
script placed somewhere outside the intended upload directory, it may
execute even though the same script wouldn't in the normal upload path.

### Insufficient blacklisting of dangerous file types
Blacklisting known-dangerous extensions is inherently incomplete — lesser
known but still-executable extensions can slip through undetected.

### Overriding the server configuration
On servers that support directory-level configuration overrides
(Apache's `.htaccess`, IIS's `web.config`), an attacker who can upload
one of these config files themselves may be able to remap an otherwise
blocked extension to an executable type for that directory — assuming
the server doesn't separately block upload of the config file itself.

### Obfuscating file extensions
A range of tricks can defeat blacklist logic that isn't rigorously
implemented: inconsistent case handling between the validation check and
the later extension-to-MIME mapping, using double extensions, adding
trailing characters that get silently stripped downstream, encoding
separator characters so validation and later processing disagree on
where the "real" extension is, injecting null-byte or semicolon
characters that cause a mismatch between how a high-level validation
language and a lower-level processing layer interpret the filename, and
exploiting Unicode normalization quirks where certain multibyte sequences
get converted into characters like dots after processing. Blacklists
that strip a dangerous substring without doing so recursively can also
be defeated by crafting a filename where removing the substring once
still leaves a valid dangerous extension behind.

### Flawed validation of file contents
More robust servers try to verify actual file properties instead of
trusting declared type — e.g. confirming an "image" actually has valid
image dimensions, or checking for a known byte signature at the start of
the file. This is stronger than Content-Type checking, but still not
foolproof — specialized tooling can craft polyglot files that pass these
signature checks while still carrying embedded malicious content.


## Race Condition: Standard upload race conditions
Well-built frameworks typically stage uploads in a sandboxed temporary
location with a randomized name, validate there, and only move the file
to its real destination once confirmed safe. Custom, hand-rolled upload
handling sometimes skips this — uploading straight to the live filesystem
and only deleting the file afterward if validation (e.g. an antivirus
scan) fails. In that brief window before deletion, the file may already
be requestable and executable by an attacker. These issues tend to be
subtle and hard to spot without visibility into server-side source.

## Race Condition: Race conditions in URL-based file uploads
Features that let a user supply a URL rather than a raw file (so the
server fetches and stores it itself) often can't rely on a framework's
built-in secure-upload handling, since the file arrives via a plain HTTP
fetch rather than a normal upload. This can lead developers to build
weaker, custom temporary-storage logic — for example, using a
predictable or brute-forceable naming scheme (such as one based on a
weak pseudo-random function) for the temporary storage location. An
attacker can also try to widen the exploitable window by making the
fetch/processing take longer — e.g. supplying an unusually large file
with the malicious payload placed early and padding after it.

## Testing Methodology
- Determine whether the server checks the actual file content or only
  the client-supplied Content-Type
- Test known extension-obfuscation techniques against any blacklist you
  encounter (case variation, double extensions, trailing characters,
  encoding tricks, null bytes/semicolons, Unicode quirks)
- Check whether the upload directory itself executes scripts at all, and
  whether other directories might
- Test whether directory-level config files (`.htaccess`, `web.config`)
  can be uploaded
- Probe for alternate upload vectors beyond the visible form — try `PUT`
  requests, use `OPTIONS` to discover supported methods
- If RCE isn't achievable, check whether HTML/SVG upload enables stored
  XSS, and whether uploaded documents get server-side parsed in a way
  that could enable XXE
- Look for timing-sensitive behavior, especially around URL-based upload
  features, that might indicate a race condition

## Prevention
- Validate against an extension whitelist, not a blacklist
- Check filenames for path traversal sequences
- Rename uploaded files to avoid overwrites/collisions
- Never place a file on the permanent filesystem before it's fully
  validated
- Prefer a well-established framework's built-in upload handling over
  custom validation logic

## Related Vulnerabilities
Directory/path traversal, Remote Code Execution, Stored XSS, XXE injection.

## References
- https://portswigger.net/web-security/file-upload