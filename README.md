# The index of Sprint's package registry

Who may publish packages under which name, and known vulnerabilities. The registry reads the main branch every minute.

## Publish your packages

The name of an owner is the name of a GitHub account or organization, in small letters: `github.com/acme` publishes `acme/charts`.

1. Make a key with `sprint key new acme`. It tells the fingerprint. Keep a copy of the key in a safe place.
2. Show that the account is yours: make a public repository `acme/sprint-key` with a file `fingerprint`, which holds only the fingerprint.
3. Open a pull request here with one new file, `owners/acme.toml`:

```toml
key = "sha256:..."
github_id = 1234567    # "id" in https://api.github.com/users/acme
```

A check compares both. After somebody has merged it, `sprint publish` works within a minute or two.

**You have lost your key?** Do the same with a new one, and change the file. Everybody who uses your packages is then asked about it. If you still have the old key, use `sprint key renew acme` instead, which needs no pull request.

## Report a vulnerability

Open a pull request with a file in `advisories/`, such as `advisories/CVE-2027-1234.toml`. Tell the owner first, and do not write about something here that has no correction yet.

```toml
[[advisory]]
id = "CVE-2027-1234"
package = "acme/charts"
title = "a file can make it write elsewhere"
affected = [">=1.0.0, <1.2.3"]
fixed = "1.2.3"
severity = "high"
url = "https://example.com/advisories/1234"
```

## For those who merge

- Removing a file changes nothing in the registry. `registry withdraw` keeps a version from being chosen.
- A changed key deserves a second look, even if the check agrees: ask the owner on another way.
- A name can be refused although the check agrees, for example if it is somebody's trademark.
