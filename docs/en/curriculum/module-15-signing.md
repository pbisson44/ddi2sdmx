---
description: >-
  Module 15 of the ddi2sdmx course (optional): sign a release with Sigstore
  so that the people who download it can check who published it, and check
  a signature before you trust a file.
---

# Module 15: Sign what you publish

!!! info "Learning objectives"
    By the end of this module, you can:

    - **O1.** Say what a signature proves that a content ID or a file hash
      does not: who published the file.
    - **O2.** Compute in Python the SHA-256 digest that a signature covers,
      and write a release whose bytes can be signed and rebuilt: canonical,
      with a fixed time.
    - **O3.** Sign release files with `ddi2sdmx sign` in a CI job, with an
      identity from the CI or from `DDI2SDMX_SIGSTORE_TOKEN`, and name the
      bundle each file gets.
    - **O4.** Check a file with `ddi2sdmx verify-signature --identity
      --issuer`, and say what each of its messages means.

**Prerequisites:** [Module 10](module-10-store.md)

**Time:** 20 min self-paced / 30 min instructor-led.

This module is optional. You need it if you publish structures that others
download and must trust: on a website, a data portal or a shared repository.

**New in this module:** `ddi2sdmx sign`, `--staging`,
`ddi2sdmx verify-signature`, `--identity`, `--issuer`, `--bundle`,
`DDI2SDMX_SIGSTORE_TOKEN`, `sign_file()`, `verify_file()`, `bundle_path()`

---

## 1. What a content ID cannot tell you

In [Module 10](module-10-store.md) you named releases by their content: a
content ID for each artefact, a hash for each file. They answer "is this the
same structure as before?". They do not answer the question of a partner who
downloads `LFS_1.0.xml` from your portal: "did the Central Statistics Office
publish this file, or did someone change it on the way?".

A hash cannot answer it because anyone can compute one. Whoever can replace
the file on the portal can replace the hash printed next to it. A
**signature** can, because only the signer can make it:

| | Content ID (Module 10) | SHA-256 of the file | Signature |
| --- | --- | --- | --- |
| Covers | The content of the artefacts, in any format or layout | The exact bytes | The exact bytes (their SHA-256) |
| Who can make it | Anyone | Anyone | Only the identity that signs |
| Proves | Two structures have the same content | The file is the one the hash names | This identity published these bytes, at a time kept in a public log |

`ddi2sdmx` signs with **Sigstore**, without a key to keep: "the identity is
the key". It works in four steps:

1. The job that signs has an **identity token** from a sign-in service (an
   OpenID Connect issuer): for example, GitHub says "this is the workflow
   `publish.yml` of the repository `example-office/lfs-release`, on its
   `main` branch".
2. Sigstore turns the token into a **short-lived certificate** that names
   that identity and its issuer.
3. The file's SHA-256 digest is signed, and the signature, with the
   certificate and the digest, is written to Sigstore's public
   **transparency log**.
4. Everything needed to check the signature later is written to a
   **bundle**, a JSON file next to the signed file.

The store of Module 10 says what you published. The signature says that it
was you who published it.

---

## 2. What a signature covers: the bytes

A signature covers the exact bytes of one file, through their SHA-256
digest. Change one byte, and the signature no longer holds. So the file you
sign must be the file you publish, and it helps if anyone can rebuild it to
the same bytes.

Write the release as in Module 10, with a fixed time and, new here,
`canonical = true`:

```toml title="lfs_1.0.toml"
physical = "LFS.xml"
questionnaire = "Ireland_LabourSurvey.xml"
agency = "IE_CSO"
dimensions = ["SEX", "REGION"]
artefact_version = "1.0.0"
prepared = 2026-10-27T12:00:00Z
canonical = true
validate = true
output_sdmx = "LFS_1.0.xml"
```

```console
$ ddi2sdmx convert --config lfs_1.0.toml
SDMX validation passed.

--- Conversion summary ---
Input          : DDI-L 3.3
Variables      : 5
Codelists      : 4
Dimensions     : 2
Attributes     : 3
Questions linked: 3
```

Compute the digest a signature of `LFS_1.0.xml` would cover. A Sigstore
bundle keeps it in base64, so print both forms:

```python
import base64
import hashlib
from pathlib import Path

data = Path("LFS_1.0.xml").read_bytes()
digest = hashlib.sha256(data).digest()
print(digest.hex())
print(base64.b64encode(digest).decode())
```

Expected output:

```text
c5c5f4d8a396c52058ea64bd41bbbf144c7927ec746225a09475d422df923f1f
xcX02KOWxSBY6mS9Qbu/FEx5J+x0YiWglHXUIt+SPx8=
```

The second line is the value you will find in the bundle, in section 3.

A hash is a name, not a seal. Change region 01, `Border`, to `Borders`, and
the forged file has a hash just as valid as the first:

```python
forged = data.replace(b">Border<", b">Borders<")
print(forged == data)
print(hashlib.sha256(forged).hexdigest())
```

Expected output:

```text
False
353fa288ae186698c611dd494c3262daefa9b69f4bf85c100f58d0182c8f958a
```

Only a signature would show that nobody you trust published that file.

Why `--canonical`? The same structures, written without it, are another
file. Write them indented, with the same time:

```console
$ ddi2sdmx convert --physical LFS.xml --questionnaire Ireland_LabourSurvey.xml \
    --agency IE_CSO --dimension SEX --dimension REGION \
    --prepared 2026-10-27T12:00:00Z --output-sdmx LFS_pretty.xml
...
Questions linked: 3
```

`canonical()` from `ddi2sdmx.canonical` turns any SDMX-ML file into the
canonical form:

```python
from ddi2sdmx.canonical import canonical

pretty = Path("LFS_pretty.xml").read_bytes()
print(hashlib.sha256(pretty).digest() == digest)
print(canonical(pretty) == data)
```

Expected output:

```text
False
True
```

Same content, other bytes: a signature of `LFS_1.0.xml` does not hold for
`LFS_pretty.xml`, though both have the same content ID. Three rules follow:

- Write the release with `--canonical` and a fixed time (`--prepared`, or
  `SOURCE_DATE_EPOCH`), so that a rebuild gives the same bytes and the same
  signature holds for it.
- Sign last, after every other step has written the file.
- Publish the file you signed, unchanged: do not re-indent it, re-encode it
  or convert it again.

[Keep every release](../guide/store.md#canonical-output-and-content-ids)
explains the canonical form.

---

## 3. Sign a release: `ddi2sdmx sign`

Signing needs the `sign` extra (Module 2):

<!-- docs-test: skip installs a package -->

```bash
pip install "ddi2sdmx[sign]"
```

`ddi2sdmx sign` takes one or more files:

```console
$ ddi2sdmx sign --help
Usage: ddi2sdmx sign [OPTIONS] FILES...

  Sign files with Sigstore; write FILE.sigstore.json next to each.
...
Options:
  --staging  Use Sigstore's staging instance, for tests.
  --help     Show this message and exit.
```

**Where the identity comes from.** `ddi2sdmx` does not open a browser to
sign you in. It takes an OpenID Connect token from the variable
`DDI2SDMX_SIGSTORE_TOKEN`, or else from the CI system it runs in: GitHub
Actions (when the workflow has the `id-token: write` permission), GitLab,
Buildkite or Google Cloud. Most offices sign in the CI job that publishes,
so the identity is the publishing workflow, not a person. If you set
`DDI2SDMX_SIGSTORE_TOKEN` yourself, set it in the job's environment, never
on the command line or in a config file: whoever holds the token can sign
as you until it expires.

Here is a GitHub Actions workflow that builds and signs the release. It is
the file `.github/workflows/publish.yml` of a repository
`example-office/lfs-release` that holds `lfs_1.0.toml` and the DDI files:

<!-- docs-test: skip a GitHub Actions workflow -->

```yaml
name: Publish the LFS structure
on: workflow_dispatch          # run by hand, from the main branch
permissions:
  contents: read
  id-token: write              # lets the job ask GitHub for an identity token
jobs:
  publish:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.12"
      - run: pip install "ddi2sdmx[sign]"
      - run: ddi2sdmx convert --config lfs_1.0.toml
      - run: ddi2sdmx sign LFS_1.0.xml
      - uses: actions/upload-artifact@v4
        with:
          name: lfs-1.0
          path: |
            LFS_1.0.xml
            LFS_1.0.xml.sigstore.json
```

The signing step needs the network (it talks to Sigstore), so it is not run
here. It prints the bundle it wrote for each file:

<!-- docs-test: skip signs with Sigstore, which needs an identity and the network -->

```console
$ ddi2sdmx sign LFS_1.0.xml
LFS_1.0.xml.sigstore.json
```

The bundle is always the signed file's name followed by `.sigstore.json`,
in the same folder. It is JSON; its main parts are:

- `verificationMaterial.certificate`: the short-lived certificate, which
  names the identity and its issuer;
- `verificationMaterial.tlogEntries`: the entry in the transparency log,
  with its index, the time it was logged (`integratedTime`) and the proof
  that it is in the log;
- `messageSignature.messageDigest`: `"algorithm": "SHA2_256"` and the
  digest in base64, the second line you printed in section 2;
- `messageSignature.signature`: the signature of that digest.

Publish the bundle next to the file: without it, nobody can check the
signature.

**The log is public, and permanent.** The entry holds the certificate, so
the identity (a workflow address or an e-mail address), the digest of the
file and the time. It does not hold the file. Sign only what you publish,
and remember that the identity you sign with is visible to anyone. To try
signing without writing to the production log, add `--staging`: it uses
Sigstore's staging services, meant for tests. A signature made there is
checked with `--staging` too.

**Several files at once.** `sign` takes several files and signs them in the
order given. It first checks that every file is there, and signs none if one
is missing:

<!-- docs-test: needs sigstore -->
<!-- docs-test: exit 1 -->

```console
$ ddi2sdmx sign LFS_1.0.xml LFS_2.0.xml
File not found: LFS_2.0.xml
```

`LFS_1.0.xml` was not signed either: nothing went to the public log. Once
signing has started, it stops at the first file that fails, and the files
before it are already signed.

Outside a CI system, with no token, it says what is missing:

<!-- docs-test: needs sigstore -->
<!-- docs-test: exit 1 -->

```console
$ ddi2sdmx sign LFS_1.0.xml
No identity to sign with: set DDI2SDMX_SIGSTORE_TOKEN, or run where an OpenID Connect token is available (GitHub Actions with 'id-token: write').
```

In a CI job that cannot get its token, such as a GitHub workflow without
`id-token: write`, the same message gives Sigstore's reason in brackets:
`No identity to sign with (GitHub: missing or insufficient OIDC token permissions, ...): set ...`.

The [provenance guide](../guide/provenance.md#signing) and the
[`sign` reference](../reference/cli.md#ddi2sdmx-sign) have more.

---

## 4. Check a signature: `ddi2sdmx verify-signature`

A signature is only worth something if you check **who** made it. Anyone
with an e-mail address or a GitHub repository can get a valid Sigstore
signature, so `verify-signature` requires the identity you expect
(`--identity`) and the service it signs in at (`--issuer`).

For the workflow of section 3, the identity is the workflow's address, with
the branch it ran on, and the issuer is GitHub Actions' token service. The
partner who downloaded `LFS_1.0.xml` and `LFS_1.0.xml.sigstore.json` runs:

<!-- docs-test: skip needs a bundle that a signing run in CI made, and the network -->

```console
$ ddi2sdmx verify-signature LFS_1.0.xml \
    --identity https://github.com/example-office/lfs-release/.github/workflows/publish.yml@refs/heads/main \
    --issuer https://token.actions.githubusercontent.com
LFS_1.0.xml: signed by https://github.com/example-office/lfs-release/.github/workflows/publish.yml@refs/heads/main
```

`verify-signature` reads the bundle next to the file; give another one with
`--bundle`. It passes only if all of these hold:

- the certificate was issued by Sigstore, and was valid when the file was
  signed;
- the certificate names the identity you gave, from the issuer you gave;
- the signature is in the transparency log, with a valid proof;
- the SHA-256 of the file you have is the digest in the bundle, and the
  signature of that digest is valid for the certificate;
- the log entry matches the bundle and the file.

When one fails, it prints `The signature of FILE does not hold:` and the
reason, and exits with 1. The reasons you will meet most:

| The reason ends with | It means |
| --- | --- |
| `Bundle message digest mismatch` | The file is not the one that was signed: changed, rebuilt with other settings, or re-indented. |
| `Certificate's SANs do not match ...; actual SANs: ...` | Someone else signed it, or you gave the wrong identity. The actual identity is listed: read it. |
| `Certificate's OIDCIssuer does not match (got ..., expected ...)` | The signer signed in at another issuer than the one you gave. |

`sign` and `verify-signature` download Sigstore's trust root (the
certificates they trust) and keep it in a cache in your home folder. With
no network, the check cannot start, and the message says so:

<!-- docs-test: skip needs a bundle that a signing run in CI made, and the network -->

```console
$ ddi2sdmx verify-signature LFS_1.0.xml \
    --identity https://github.com/example-office/lfs-release/.github/workflows/publish.yml@refs/heads/main \
    --issuer https://token.actions.githubusercontent.com
Could not check LFS_1.0.xml: Sigstore's trust root could not be fetched, and checking needs the network (Failed to refresh TUF metadata).
```

`Could not check` means the file was not checked at all: no network to
Sigstore, not a bad signature. Try again with network. Only a failed check
says `does not hold`. A bundle that is damaged, or is not a bundle at all,
gives a third message: `LFS_1.0.xml.sigstore.json is not a Sigstore bundle`.

Without the bundle, nothing is checked either:

<!-- docs-test: exit 1 -->

```console
$ ddi2sdmx verify-signature LFS_1.0.xml \
    --identity https://github.com/example-office/lfs-release/.github/workflows/publish.yml@refs/heads/main \
    --issuer https://token.actions.githubusercontent.com
File not found: LFS_1.0.xml.sigstore.json
```

`--identity` and `--issuer` are both required:

<!-- docs-test: exit 2 -->

```console
$ ddi2sdmx verify-signature LFS_1.0.xml
Usage: ddi2sdmx verify-signature [OPTIONS] FILE
Try 'ddi2sdmx verify-signature --help' for help.

Error: Missing option '--identity'.
```

Like any `ddi2sdmx` command, a failure exits with a non-zero code, so a
partner's nightly job can refuse to load a file whose signature does not
hold. See the [`verify-signature` reference](../reference/cli.md#ddi2sdmx-verify-signature).

---

## 5. From Python

`ddi2sdmx.signing` has the same three pieces. `bundle_path()` gives the
bundle's name without signing anything:

```python
from pathlib import Path

from ddi2sdmx.signing import bundle_path

print(bundle_path(Path("LFS_1.0.xml")))
```

Expected output:

```text
LFS_1.0.xml.sigstore.json
```

`sign_file()` signs one file and returns its bundle; `verify_file()` checks
one and returns nothing when the signature holds. Both need the network:

<!-- docs-test: skip signs with Sigstore, which needs an identity and the network -->

```python
from ddi2sdmx.exceptions import Ddi2SdmxError
from ddi2sdmx.signing import sign_file, verify_file

bundle = sign_file("LFS_1.0.xml")  # LFS_1.0.xml.sigstore.json
try:
    verify_file(
        "LFS_1.0.xml",
        identity="https://github.com/example-office/lfs-release/.github/workflows/publish.yml@refs/heads/main",
        issuer="https://token.actions.githubusercontent.com",
        bundle=bundle,
    )
except Ddi2SdmxError as error:
    print(error)
```

A failure raises `Ddi2SdmxError` with the same message as the command line.
Both take `staging=True` for Sigstore's staging services. The
[API reference](../reference/api/operations.md) lists the arguments.

---

## Exercises

!!! example "Scenario"
    The Central Statistics Office publishes the structure of the Labour
    Force Survey, `LFS_1.0.xml` and `LFS_1.0.json`, on its open-data portal.
    A partner agency loads them into its own registry every night. Its
    security team asks two questions: how do we know these files are yours,
    and how does our nightly job check it? The office's releases are built
    by the workflow `publish.yml` of the repository
    `example-office/lfs-release`, on its `main` branch.

**Exercise 1 (O1, O2).** Write the SDMX-JSON release, `LFS_1.0.json`, from
`lfs_1.0.toml`. Compute its SHA-256 digest, in hex and in base64. The portal
already prints the hex digest next to each download link: why does that not
answer the security team?

??? success "Answer"
    ```console
    $ ddi2sdmx convert --config lfs_1.0.toml --format sdmx-json-2.0 \
        --output-sdmx LFS_1.0.json
    SDMX validation passed.
    ...
    Questions linked: 3
    ```

    ```python
    import base64
    import hashlib
    from pathlib import Path

    digest = hashlib.sha256(Path("LFS_1.0.json").read_bytes()).digest()
    print(digest.hex())
    print(base64.b64encode(digest).decode())
    ```

    Expected output:

    ```text
    3335242b673f9a77fdf103f0900efa196b18a34f3baa03ee7b23c51cfd577ddb
    MzUkK2c/mnf98QPwkA76GWsYo087qgPueyPFHP1Xfds=
    ```

    The hex digest shows that a download is the file the portal names. But
    anyone who can change the file on the portal can change the digest
    next to it. It does not say who made the file; a signature does.

**Exercise 2 (O2).** An auditor rebuilds the release from `lfs_1.0.toml`
into `rebuilt.xml`. A colleague rebuilds it too, into `late.xml`, but with
`--prepared 2027-01-01T00:00:00Z`. Check in Python which of the two has the
bytes of `LFS_1.0.xml`. Would the signature of `LFS_1.0.xml` hold for each?

??? success "Answer"
    ```console
    $ ddi2sdmx convert --config lfs_1.0.toml --output-sdmx rebuilt.xml
    ...
    $ ddi2sdmx convert --config lfs_1.0.toml --prepared 2027-01-01T00:00:00Z \
        --output-sdmx late.xml
    ...
    ```

    ```python
    import hashlib
    from pathlib import Path


    def sha256(name):
        return hashlib.sha256(Path(name).read_bytes()).hexdigest()


    print(sha256("rebuilt.xml") == sha256("LFS_1.0.xml"))
    print(sha256("late.xml") == sha256("LFS_1.0.xml"))
    ```

    Expected output:

    ```text
    True
    False
    ```

    `rebuilt.xml` has the same bytes, so the published bundle holds for
    it: `verify-signature rebuilt.xml --bundle LFS_1.0.xml.sigstore.json`
    with the office's identity proves that what the office published is
    what the DDI files and the config give. `late.xml` has another
    `Prepared` time in its header:
    same content ID, other bytes, and the check would fail with
    `Bundle message digest mismatch`.

**Exercise 3 (O3).** Change the workflow of section 3 so that it signs both
`LFS_1.0.xml` and `LFS_1.0.json`. Which permission must the workflow keep,
and which four files does it upload? Check the bundle names in Python, and
check that both files exist before you sign.

??? success "Answer"
    The steps that convert and sign become:

    <!-- docs-test: skip part of a GitHub Actions workflow -->

    ```yaml
          - run: ddi2sdmx convert --config lfs_1.0.toml
          - run: ddi2sdmx convert --config lfs_1.0.toml --format sdmx-json-2.0 --output-sdmx LFS_1.0.json
          - run: ddi2sdmx sign LFS_1.0.xml LFS_1.0.json
    ```

    The workflow keeps `permissions: id-token: write`: without it, the job
    gets no identity token. `sign` prints one bundle per file:

    <!-- docs-test: skip signs with Sigstore, which needs an identity and the network -->

    ```console
    $ ddi2sdmx sign LFS_1.0.xml LFS_1.0.json
    LFS_1.0.xml.sigstore.json
    LFS_1.0.json.sigstore.json
    ```

    ```python
    from pathlib import Path

    from ddi2sdmx.signing import bundle_path

    files = [Path("LFS_1.0.xml"), Path("LFS_1.0.json")]
    print([str(f) for f in files if not f.is_file()])
    for f in files:
        print(bundle_path(f))
    ```

    Expected output:

    ```text
    []
    LFS_1.0.xml.sigstore.json
    LFS_1.0.json.sigstore.json
    ```

    The upload step lists the four: the two releases and their two
    bundles. An empty list of missing files means `sign` signs both: with
    one missing, it would sign neither, and say which file it lacks.

**Exercise 4 (O4).** Write the command the partner's nightly job runs to
check `LFS_1.0.xml`. The first night it fails with
`File not found: LFS_1.0.xml.sigstore.json`. The next nights it fails with
each of these: what does each mean, and what should the job do?

- `Could not check LFS_1.0.xml: Sigstore's trust root could not be fetched, and checking needs the network (Failed to refresh TUF metadata).`
- `The signature of LFS_1.0.xml does not hold: Bundle message digest mismatch`

??? success "Answer"
    The first night, the job downloaded the file but not its bundle:

    <!-- docs-test: exit 1 -->

    ```console
    $ ddi2sdmx verify-signature LFS_1.0.xml \
        --identity https://github.com/example-office/lfs-release/.github/workflows/publish.yml@refs/heads/main \
        --issuer https://token.actions.githubusercontent.com
    File not found: LFS_1.0.xml.sigstore.json
    ```

    Download `LFS_1.0.xml.sigstore.json` too, next to the file.

    - `Could not check ...`: the job could not reach Sigstore. The file
      was not checked. Do not load it; retry when the network is back.
    - `Bundle message digest mismatch`: the file is not the one the office
      signed. Do not load it, and tell the office.

    In both cases the command exits with 1, so the job stops before it
    loads the file.

---

## Quiz

???+ question "Question 1 (O1): The portal prints the SHA-256 of `LFS_1.0.xml` next to the download link. What does that hash prove on its own?"
    **A.** That the Central Statistics Office published the file.

    **B.** That the file you downloaded is the one the hash names, and
    nothing about who made it.

    **C.** That the file is valid SDMX.

    **D.** That the file was logged in a public log.

    ??? success "Answer"
        **B.** Anyone can compute a hash, including someone who changed the
        file and the hash next to it. Only a signature ties the bytes to an
        identity.

???+ question "Question 2 (O1): What does a Sigstore signature prove that a content ID does not?"
    **A.** That the structure is valid SDMX.

    **B.** That two files have the same content in any format.

    **C.** That a given identity published these exact bytes, at a time
    kept in a public log.

    **D.** That the structure was rebuilt from the DDI file.

    ??? success "Answer"
        **C.** A content ID names content: anyone can compute it. A signature
        can only be made by the identity that signs, and the transparency
        log records when. Rebuilding (D) is what the store and lineage of
        Module 10 check.

???+ question "Question 3 (O2): You sign `LFS_1.0.xml`, then convert again from the command line, without `--canonical`, to the same file name, and publish it. What happens when a partner checks it?"
    **A.** It passes: the content ID has not changed.

    **B.** It fails with `Bundle message digest mismatch`.

    **C.** It fails with `File not found`.

    **D.** It passes, with a warning.

    ??? success "Answer"
        **B.** A signature covers bytes, through their SHA-256 digest. The
        indented file has the same content but other bytes. Sign last, and
        publish the file you signed.

???+ question "Question 4 (O3): Which files does `ddi2sdmx sign LFS_1.0.xml LFS_1.0.json` write?"
    **A.** `LFS_1.0.sig`

    **B.** `LFS_1.0.xml.sig` and `LFS_1.0.json.sig`

    **C.** `LFS_1.0.xml.sigstore.json` and `LFS_1.0.json.sigstore.json`

    **D.** None: the signatures are only in the transparency log.

    ??? success "Answer"
        **C.** Each file gets a bundle next to it, named after it with
        `.sigstore.json`. The log holds an entry too, but the partner needs
        the bundle to check the file.

???+ question "Question 5 (O3): Where does `ddi2sdmx sign` get the identity it signs with?"
    **A.** From a private key file in your home folder.

    **B.** From a browser sign-in it opens.

    **C.** From `DDI2SDMX_SIGSTORE_TOKEN`, or from the CI system it runs in,
    such as GitHub Actions with `id-token: write`.

    **D.** From the agency in the config file.

    ??? success "Answer"
        **C.** There is no key to keep: the identity token is turned into a
        short-lived certificate. `ddi2sdmx` does not open a browser; set the
        token in the environment, never on the command line or in a file.

???+ question "Question 6 (O4): Why does `verify-signature` require `--identity` and `--issuer`?"
    **A.** To send them to the registry.

    **B.** Anyone can get a valid Sigstore signature; what matters is that
    the identity you trust made it.

    **C.** To find the bundle.

    **D.** They are only needed with `--staging`.

    ??? success "Answer"
        **B.** A forger can sign a forged file with their own identity, and
        that signature is valid. Only the check against the identity you
        expect, from the issuer you expect, catches it.

???+ question "Question 7 (O4): `verify-signature` prints `Could not check LFS_1.0.xml: Sigstore's trust root could not be fetched, and checking needs the network (Failed to refresh TUF metadata).` What do you conclude?"
    **A.** The file was changed after it was signed.

    **B.** Someone else signed the file.

    **C.** The check could not reach Sigstore, so the file was not checked.

    **D.** The bundle is missing.

    ??? success "Answer"
        **C.** The trust root could not be downloaded: a network problem, not
        a verdict on the file. A verdict starts with `does not hold`: a
        changed file gives `Bundle message digest mismatch`, another signer
        `Certificate's SANs do not match`. A missing bundle gives
        `File not found`.

---

## Check yourself

- [ ] I can say what a signature proves that a content ID or a file hash
  does not. (O1)
- [ ] I can compute the SHA-256 digest a signature covers, and write a
  release that can be signed and rebuilt to the same bytes. (O2)
- [ ] I can sign release files with `ddi2sdmx sign` in a CI job, and name
  the bundle each file gets. (O3)
- [ ] I can check a file with `ddi2sdmx verify-signature --identity
  --issuer`, and say what its messages mean. (O4)

---

!!! tip "Instructor notes"
    - **Prepare the demo before class.** Signing needs the network and an
      identity, which a classroom rarely has. Beforehand, run the workflow
      of section 3 with `ddi2sdmx sign --staging` in a test repository, and
      download `LFS_1.0.xml` and its bundle. In class, open the bundle, find
      `messageSignature.messageDigest.digest`, and compare it with the
      base64 digest printed in section 2. If the room has network, check
      the file live with `verify-signature --staging`, then edit one
      character and check again.
    - **Common mistake:** the file is converted again after signing, or a
      later step re-indents it. Symptom: `Bundle message digest mismatch`
      on a file whose content looks the same. Sign last; publish the file
      you signed.
    - **Common mistake:** the workflow has no `id-token: write` permission.
      Symptom: `No identity to sign with (GitHub: missing or insufficient
      OIDC token permissions, ...)`. Add the permission.
    - **Common mistake:** the wrong ref in `--identity`, for example
      `@refs/heads/main` for a run started from a tag. Symptom:
      `Certificate's SANs do not match ...`. The message lists the actual
      identity: read it, and decide whether you trust it before you copy it.
    - **Common mistake:** reading `Could not check` as a forged file. It is
      the network; and the file was not checked, so it must not be loaded
      either.
    - **Discussion:** the identity is written to a public log, for good.
      Should your office sign as a person (an e-mail address) or as a
      workflow? Who may change the workflow, and so sign in the office's
      name?
    - **Extension activity:** fast finishers sign the provenance file of
      Module 9 alongside the structure, as in the
      [provenance guide](../guide/provenance.md#signing), and write the
      `verify-signature` commands a partner would run for both.
