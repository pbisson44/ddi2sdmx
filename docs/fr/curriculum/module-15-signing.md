---
description: >-
  Module 15 du cours ddi2sdmx (module facultatif) : signer une version avec
  Sigstore pour que ceux qui la téléchargent puissent vérifier qui l'a publiée,
  et vérifier une signature avant de faire confiance à un fichier.
---

# Module 15 : Signer ce que vous publiez

!!! info "Objectifs d'apprentissage"
    À la fin de ce module, vous pouvez :

    - **O1.** Dire ce que prouve une signature, et que ne prouvent ni un
      identifiant de contenu ni l'empreinte d'un fichier : qui a publié le
      fichier.
    - **O2.** Calculer en Python l'empreinte SHA-256 que couvre une signature,
      et écrire une version dont les octets peuvent être signés et
      reconstruits : canonique, avec une heure fixe.
    - **O3.** Signer les fichiers d'une version avec `ddi2sdmx sign` dans une
      tâche d'intégration continue (CI), avec une identité qui vient de la CI
      ou de `DDI2SDMX_SIGSTORE_TOKEN`, et nommer le paquet de signature que
      reçoit chaque fichier.
    - **O4.** Vérifier un fichier avec `ddi2sdmx verify-signature --identity
      --issuer`, et dire ce que veut dire chacun de ses messages.

**Prérequis :** [Module 10](module-10-store.md)

**Durée :** 20 min en autonomie / 30 min avec instructeur.

Ce module est facultatif. Vous en avez besoin si vous publiez des structures
que d'autres téléchargent et doivent pouvoir croire : sur un site Web, un
portail de données ou un dépôt partagé.

**Nouveau dans ce module :** `ddi2sdmx sign`, `--staging`,
`ddi2sdmx verify-signature`, `--identity`, `--issuer`, `--bundle`,
`DDI2SDMX_SIGSTORE_TOKEN`, `sign_file()`, `verify_file()`, `bundle_path()`

---

## 1. Ce qu'un identifiant de contenu ne peut pas vous dire

Au [Module 10](module-10-store.md), vous avez nommé les versions par leur
contenu : un identifiant de contenu pour chaque artefact, une empreinte pour
chaque fichier. Ils répondent à « est-ce la même structure qu'avant ? ». Ils
ne répondent pas à la question d'un partenaire qui télécharge `LFS_1.0.xml`
sur votre portail : « l'Office central de statistique a-t-il publié ce
fichier, ou quelqu'un l'a-t-il modifié en chemin ? ».

Une empreinte ne peut pas y répondre, car n'importe qui peut en calculer une.
Qui peut remplacer le fichier sur le portail peut aussi remplacer l'empreinte
affichée à côté. Une **signature** le peut, car seul le signataire peut la
faire :

| | Identifiant de contenu (module 10) | SHA-256 du fichier | Signature |
| --- | --- | --- | --- |
| Couvre | Le contenu des artefacts, dans n'importe quel format ou mise en forme | Les octets exacts | Les octets exacts (leur SHA-256) |
| Qui peut le faire | N'importe qui | N'importe qui | Seule l'identité qui signe |
| Prouve | Deux structures ont le même contenu | Le fichier est celui que nomme l'empreinte | Cette identité a publié ces octets, à une heure gardée dans un journal public |

`ddi2sdmx` signe avec **Sigstore**, sans clé à garder : « l'identité est la
clé ». Cela se fait en quatre étapes :

1. La tâche qui signe a un **jeton d'identité** remis par un service de
   connexion (un émetteur OpenID Connect) : par exemple, GitHub dit « ceci
   est le flux de travail `publish.yml` du dépôt
   `example-office/lfs-release`, sur sa branche `main` ».
2. Sigstore échange le jeton contre un **certificat de courte durée** qui
   nomme cette identité et son émetteur.
3. L'empreinte SHA-256 du fichier est signée, et la signature, avec le
   certificat et l'empreinte, est écrite dans le **journal de transparence**
   public de Sigstore.
4. Tout ce qu'il faut pour vérifier la signature plus tard est écrit dans un
   **paquet de signature** (*bundle*), un fichier JSON placé à côté du
   fichier signé.

Le magasin du module 10 dit ce que vous avez publié. La signature dit que
c'est vous qui l'avez publié.

---

## 2. Ce que couvre une signature : les octets

Une signature couvre les octets exacts d'un fichier, par leur empreinte
SHA-256. Changez un octet, et la signature ne tient plus. Le fichier que vous
signez doit donc être celui que vous publiez, et il est utile que chacun
puisse le reconstruire aux mêmes octets.

Écrivez la version comme au module 10, avec une heure fixe et, c'est nouveau
ici, `canonical = true` :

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

Calculez l'empreinte que couvrirait une signature de `LFS_1.0.xml`. Un paquet
Sigstore la garde en base64 ; affichez les deux formes :

```python
import base64
import hashlib
from pathlib import Path

data = Path("LFS_1.0.xml").read_bytes()
digest = hashlib.sha256(data).digest()
print(digest.hex())
print(base64.b64encode(digest).decode())
```

Sortie attendue :

```text
c5c5f4d8a396c52058ea64bd41bbbf144c7927ec746225a09475d422df923f1f
xcX02KOWxSBY6mS9Qbu/FEx5J+x0YiWglHXUIt+SPx8=
```

La seconde ligne est la valeur que vous trouverez dans le paquet, à la
section 3.

Une empreinte est un nom, pas un sceau. Changez la région 01, `Border`, en
`Borders`, et le fichier falsifié a une empreinte tout aussi valide que la
première :

```python
forged = data.replace(b">Border<", b">Borders<")
print(forged == data)
print(hashlib.sha256(forged).hexdigest())
```

Sortie attendue :

```text
False
353fa288ae186698c611dd494c3262daefa9b69f4bf85c100f58d0182c8f958a
```

Seule une signature montrerait que personne en qui vous avez confiance n'a
publié ce fichier.

Pourquoi `--canonical` ? Les mêmes structures, écrites sans cette option,
forment un autre fichier. Écrivez-les indentées, avec la même heure :

```console
$ ddi2sdmx convert --physical LFS.xml --questionnaire Ireland_LabourSurvey.xml \
    --agency IE_CSO --dimension SEX --dimension REGION \
    --prepared 2026-10-27T12:00:00Z --output-sdmx LFS_pretty.xml
...
Questions linked: 3
```

`canonical()`, de `ddi2sdmx.canonical`, met n'importe quel fichier SDMX-ML
sous la forme canonique :

```python
from ddi2sdmx.canonical import canonical

pretty = Path("LFS_pretty.xml").read_bytes()
print(hashlib.sha256(pretty).digest() == digest)
print(canonical(pretty) == data)
```

Sortie attendue :

```text
False
True
```

Même contenu, autres octets : une signature de `LFS_1.0.xml` ne tient pas
pour `LFS_pretty.xml`, bien que les deux aient le même identifiant de
contenu. Trois règles en découlent :

- Écrivez la version avec `--canonical` et une heure fixe (`--prepared`, ou
  `SOURCE_DATE_EPOCH`), pour qu'une reconstruction donne les mêmes octets et
  que la même signature tienne pour elle.
- Signez en dernier, une fois que toutes les autres étapes ont écrit le
  fichier.
- Publiez le fichier que vous avez signé, sans le modifier : ne le
  réindentez pas, ne le réencodez pas, ne le convertissez pas de nouveau.

[Garder chaque version](../guide/store.md#sortie-canonique-et-identifiants-de-contenu)
explique la forme canonique.

---

## 3. Signer une version : `ddi2sdmx sign`

La signature demande l'extra `sign` (module 2) :

<!-- docs-test: skip installs a package -->

```bash
pip install "ddi2sdmx[sign]"
```

`ddi2sdmx sign` prend un ou plusieurs fichiers :

```console
$ ddi2sdmx sign --help
Usage: ddi2sdmx sign [OPTIONS] FILES...

  Signe des fichiers avec Sigstore ; écrit FICHIER.sigstore.json.
...
```

**D'où vient l'identité.** `ddi2sdmx` n'ouvre pas de navigateur pour vous
connecter. Il prend un jeton OpenID Connect dans la variable
`DDI2SDMX_SIGSTORE_TOKEN`, ou sinon auprès du système de CI dans lequel il
s'exécute : GitHub Actions (quand le flux de travail a la permission
`id-token: write`), GitLab, Buildkite ou Google Cloud. La plupart des bureaux
signent dans la tâche de CI qui publie : l'identité est donc le flux de
travail de publication, et non une personne. Si vous définissez vous-même
`DDI2SDMX_SIGSTORE_TOKEN`, définissez-la dans l'environnement de la tâche,
jamais sur la ligne de commande ni dans un fichier de configuration :
quiconque détient le jeton peut signer en votre nom jusqu'à ce qu'il expire.

Voici un flux de travail (*workflow*) GitHub Actions qui construit et signe
la version. C'est le fichier `.github/workflows/publish.yml` d'un dépôt
`example-office/lfs-release` qui contient `lfs_1.0.toml` et les fichiers
DDI :

<!-- docs-test: skip a GitHub Actions workflow -->

```yaml
name: Publish the LFS structure
on: workflow_dispatch          # lancé à la main, depuis la branche main
permissions:
  contents: read
  id-token: write              # permet à la tâche de demander un jeton d'identité à GitHub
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

L'étape de signature a besoin du réseau (elle communique avec Sigstore) :
elle n'est donc pas exécutée ici. Elle affiche le paquet qu'elle a écrit pour
chaque fichier :

<!-- docs-test: skip signs with Sigstore, which needs an identity and the network -->

```console
$ ddi2sdmx sign LFS_1.0.xml
LFS_1.0.xml.sigstore.json
```

Le paquet porte toujours le nom du fichier signé suivi de `.sigstore.json`,
dans le même dossier. C'est du JSON ; ses parties principales sont :

- `verificationMaterial.certificate` : le certificat de courte durée, qui
  nomme l'identité et son émetteur ;
- `verificationMaterial.tlogEntries` : l'entrée du journal de transparence,
  avec son index, l'heure à laquelle elle a été journalisée
  (`integratedTime`) et la preuve qu'elle est dans le journal ;
- `messageSignature.messageDigest` : `"algorithm": "SHA2_256"` et
  l'empreinte en base64, la seconde ligne que vous avez affichée à la
  section 2 ;
- `messageSignature.signature` : la signature de cette empreinte.

Publiez le paquet à côté du fichier : sans lui, personne ne peut vérifier la
signature.

**Le journal est public, et permanent.** L'entrée contient le certificat,
donc l'identité (l'adresse d'un flux de travail ou une adresse courriel),
l'empreinte du fichier et l'heure. Elle ne contient pas le fichier. Ne signez
que ce que vous publiez, et rappelez-vous que l'identité avec laquelle vous
signez est visible de tous. Pour essayer la signature sans écrire dans le
journal de production, ajoutez `--staging` : l'option utilise les services
de préproduction de Sigstore, prévus pour les essais. Une signature faite là
se vérifie aussi avec `--staging`.

**Plusieurs fichiers à la fois.** `sign` accepte plusieurs fichiers et les
signe dans l'ordre donné. Il vérifie d'abord que chaque fichier est là, et
n'en signe aucun s'il en manque un :

<!-- docs-test: needs sigstore -->
<!-- docs-test: exit 1 -->

```console
$ ddi2sdmx sign LFS_1.0.xml LFS_2.0.xml
File not found: LFS_2.0.xml
```

`LFS_1.0.xml` n'a pas été signé non plus : rien n'est allé dans le journal
public. Une fois la signature commencée, la commande s'arrête au premier
fichier qui échoue, et ceux qui le précèdent sont déjà signés.

Hors d'un système de CI, sans jeton, la commande dit ce qui manque :

<!-- docs-test: needs sigstore -->
<!-- docs-test: exit 1 -->

```console
$ ddi2sdmx sign LFS_1.0.xml
No identity to sign with: set DDI2SDMX_SIGSTORE_TOKEN, or run where an OpenID Connect token is available (GitHub Actions with 'id-token: write').
```

Dans une tâche de CI qui n'obtient pas son jeton, comme un flux de travail
GitHub sans `id-token: write`, le même message donne la raison de Sigstore
entre parenthèses :
`No identity to sign with (GitHub: missing or insufficient OIDC token permissions, ...): set ...`.

Le [guide Provenance](../guide/provenance.md#signature) et la
[référence de `sign`](../reference/cli.md#ddi2sdmx-sign) en disent plus.

---

## 4. Vérifier une signature : `ddi2sdmx verify-signature`

Une signature ne vaut quelque chose que si vous vérifiez **qui** l'a faite.
Quiconque a une adresse courriel ou un dépôt GitHub peut obtenir une
signature Sigstore valide ; `verify-signature` exige donc l'identité que vous
attendez (`--identity`) et le service auprès duquel elle se connecte
(`--issuer`).

Pour le flux de travail de la section 3, l'identité est l'adresse du flux de
travail, avec la branche sur laquelle il s'est exécuté, et l'émetteur est le
service de jetons de GitHub Actions. Le partenaire qui a téléchargé
`LFS_1.0.xml` et `LFS_1.0.xml.sigstore.json` lance :

<!-- docs-test: skip needs a bundle that a signing run in CI made, and the network -->

```console
$ ddi2sdmx verify-signature LFS_1.0.xml \
    --identity https://github.com/example-office/lfs-release/.github/workflows/publish.yml@refs/heads/main \
    --issuer https://token.actions.githubusercontent.com
LFS_1.0.xml: signed by https://github.com/example-office/lfs-release/.github/workflows/publish.yml@refs/heads/main
```

`verify-signature` lit le paquet placé à côté du fichier ; donnez-en un autre
avec `--bundle`. La vérification ne réussit que si toutes ces conditions sont
remplies :

- le certificat a été délivré par Sigstore, et il était valide au moment de
  la signature ;
- le certificat nomme l'identité que vous avez donnée, venant de l'émetteur
  que vous avez donné ;
- la signature est dans le journal de transparence, avec une preuve valide ;
- le SHA-256 du fichier que vous avez est l'empreinte du paquet, et la
  signature de cette empreinte est valide pour le certificat ;
- l'entrée du journal correspond au paquet et au fichier.

Quand l'une d'elles échoue, la commande affiche
`The signature of FILE does not hold:` suivi de la raison, et se termine avec
le code 1. Les raisons que vous rencontrerez le plus souvent :

| La raison se termine par | Elle veut dire |
| --- | --- |
| `Bundle message digest mismatch` | Le fichier n'est pas celui qui a été signé : modifié, reconstruit avec d'autres paramètres ou réindenté. |
| `Certificate's SANs do not match ...; actual SANs: ...` | Quelqu'un d'autre l'a signé, ou vous avez donné la mauvaise identité. L'identité réelle est indiquée : lisez-la. |
| `Certificate's OIDCIssuer does not match (got ..., expected ...)` | Le signataire s'est connecté auprès d'un autre émetteur que celui que vous avez donné. |

`sign` et `verify-signature` téléchargent la racine de confiance de Sigstore
(les certificats auxquels ils font confiance) et la gardent dans un cache de
votre dossier personnel. Sans réseau, la vérification ne peut pas commencer,
et le message le dit :

<!-- docs-test: skip needs a bundle that a signing run in CI made, and the network -->

```console
$ ddi2sdmx verify-signature LFS_1.0.xml \
    --identity https://github.com/example-office/lfs-release/.github/workflows/publish.yml@refs/heads/main \
    --issuer https://token.actions.githubusercontent.com
Could not check LFS_1.0.xml: Sigstore's trust root could not be fetched, and checking needs the network (Failed to refresh TUF metadata).
```

`Could not check` veut dire que le fichier n'a pas été vérifié du tout : pas
de réseau vers Sigstore, et non une mauvaise signature. Réessayez avec le
réseau. Seule une vérification qui échoue dit `does not hold`. Un paquet
abîmé, ou qui n'est pas un paquet du tout, donne un troisième message :
`LFS_1.0.xml.sigstore.json is not a Sigstore bundle`.

Sans le paquet, rien n'est vérifié non plus :

<!-- docs-test: exit 1 -->

```console
$ ddi2sdmx verify-signature LFS_1.0.xml \
    --identity https://github.com/example-office/lfs-release/.github/workflows/publish.yml@refs/heads/main \
    --issuer https://token.actions.githubusercontent.com
File not found: LFS_1.0.xml.sigstore.json
```

`--identity` et `--issuer` sont tous deux obligatoires :

<!-- docs-test: exit 2 -->

```console
$ ddi2sdmx verify-signature LFS_1.0.xml
Usage: ddi2sdmx verify-signature [OPTIONS] FILE
Try 'ddi2sdmx verify-signature --help' for help.

Error: Missing option '--identity'.
```

Comme pour toute commande `ddi2sdmx`, un échec se termine avec un code non
nul : la tâche nocturne d'un partenaire peut donc refuser de charger un
fichier dont la signature ne tient pas. Voyez la
[référence de `verify-signature`](../reference/cli.md#ddi2sdmx-verify-signature).

---

## 5. En Python

`ddi2sdmx.signing` offre les trois mêmes éléments. `bundle_path()` donne le
nom du paquet sans rien signer :

```python
from pathlib import Path

from ddi2sdmx.signing import bundle_path

print(bundle_path(Path("LFS_1.0.xml")))
```

Sortie attendue :

```text
LFS_1.0.xml.sigstore.json
```

`sign_file()` signe un fichier et renvoie son paquet ; `verify_file()` en
vérifie un et ne renvoie rien quand la signature tient. Les deux ont besoin du
réseau :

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

Un échec lève `Ddi2SdmxError`, avec le même message qu'en ligne de commande.
Les deux acceptent `staging=True` pour les services de préproduction de
Sigstore. La [référence de l'API](../reference/api/operations.md) liste les
arguments.

---

## Exercices

!!! example "Scénario"
    L'Office central de statistique publie la structure de l'Enquête sur la
    population active, `LFS_1.0.xml` et `LFS_1.0.json`, sur son portail de
    données ouvertes. Une agence partenaire les charge chaque nuit dans son
    propre registre. Son équipe de sécurité pose deux questions : comment
    savoir que ces fichiers viennent bien de vous, et comment notre tâche
    nocturne peut-elle le vérifier ? Les versions de l'office sont construites
    par le flux de travail `publish.yml` du dépôt
    `example-office/lfs-release`, sur sa branche `main`.

**Exercice 1 (O1, O2).** Écrivez la version SDMX-JSON, `LFS_1.0.json`, à
partir de `lfs_1.0.toml`. Calculez son empreinte SHA-256, en hexadécimal et
en base64. Le portail affiche déjà l'empreinte hexadécimale à côté de chaque
lien de téléchargement : pourquoi cela ne répond-il pas à l'équipe de
sécurité ?

??? success "Réponse"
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

    Sortie attendue :

    ```text
    3335242b673f9a77fdf103f0900efa196b18a34f3baa03ee7b23c51cfd577ddb
    MzUkK2c/mnf98QPwkA76GWsYo087qgPueyPFHP1Xfds=
    ```

    L'empreinte hexadécimale montre qu'un téléchargement est bien le fichier
    que nomme le portail. Mais quiconque peut modifier le fichier sur le
    portail peut aussi modifier l'empreinte affichée à côté. Elle ne dit pas
    qui a fait le fichier ; une signature, si.

**Exercice 2 (O2).** Un vérificateur reconstruit la version à partir de
`lfs_1.0.toml`, dans `rebuilt.xml`. Un collègue la reconstruit aussi, dans
`late.xml`, mais avec `--prepared 2027-01-01T00:00:00Z`. Vérifiez en Python
lequel des deux a les octets de `LFS_1.0.xml`. La signature de `LFS_1.0.xml`
tiendrait-elle pour chacun ?

??? success "Réponse"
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

    Sortie attendue :

    ```text
    True
    False
    ```

    `rebuilt.xml` a les mêmes octets : le paquet publié tient donc pour lui.
    `verify-signature rebuilt.xml --bundle LFS_1.0.xml.sigstore.json`, avec
    l'identité de l'office, prouve que ce que l'office a publié est bien ce
    que donnent les fichiers DDI et la configuration. `late.xml` a une autre
    heure `Prepared` dans son en-tête : même identifiant de contenu, autres
    octets, et la vérification échouerait avec
    `Bundle message digest mismatch`.

**Exercice 3 (O3).** Modifiez le flux de travail de la section 3 pour qu'il
signe à la fois `LFS_1.0.xml` et `LFS_1.0.json`. Quelle permission le flux de
travail doit-il garder, et quels quatre fichiers téléverse-t-il ? Vérifiez
les noms des paquets en Python, et vérifiez que les deux fichiers existent
avant de signer.

??? success "Réponse"
    Les étapes qui convertissent et signent deviennent :

    <!-- docs-test: skip part of a GitHub Actions workflow -->

    ```yaml
          - run: ddi2sdmx convert --config lfs_1.0.toml
          - run: ddi2sdmx convert --config lfs_1.0.toml --format sdmx-json-2.0 --output-sdmx LFS_1.0.json
          - run: ddi2sdmx sign LFS_1.0.xml LFS_1.0.json
    ```

    Le flux de travail garde `permissions: id-token: write` : sans elle, la
    tâche ne reçoit pas de jeton d'identité. `sign` affiche un paquet par
    fichier :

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

    Sortie attendue :

    ```text
    []
    LFS_1.0.xml.sigstore.json
    LFS_1.0.json.sigstore.json
    ```

    L'étape de téléversement liste les quatre : les deux versions et leurs
    deux paquets. Une liste vide de fichiers manquants veut dire que `sign`
    signera les deux : s'il en manquait un, il n'en signerait aucun, et
    dirait lequel il ne trouve pas.

**Exercice 4 (O4).** Écrivez la commande que lance la tâche nocturne du
partenaire pour vérifier `LFS_1.0.xml`. La première nuit, elle échoue avec
`File not found: LFS_1.0.xml.sigstore.json`. Les nuits suivantes, elle échoue
avec chacun de ces messages : que veut dire chacun, et que doit faire la
tâche ?

- `Could not check LFS_1.0.xml: Sigstore's trust root could not be fetched, and checking needs the network (Failed to refresh TUF metadata).`
- `The signature of LFS_1.0.xml does not hold: Bundle message digest mismatch`

??? success "Réponse"
    La première nuit, la tâche a téléchargé le fichier, mais pas son paquet :

    <!-- docs-test: exit 1 -->

    ```console
    $ ddi2sdmx verify-signature LFS_1.0.xml \
        --identity https://github.com/example-office/lfs-release/.github/workflows/publish.yml@refs/heads/main \
        --issuer https://token.actions.githubusercontent.com
    File not found: LFS_1.0.xml.sigstore.json
    ```

    Téléchargez aussi `LFS_1.0.xml.sigstore.json`, à côté du fichier.

    - `Could not check ...` : la tâche n'a pas pu joindre
      Sigstore. Le fichier n'a pas été vérifié. Ne le chargez pas ;
      réessayez quand le réseau est rétabli.
    - `Bundle message digest mismatch` : le fichier n'est pas celui que
      l'office a signé. Ne le chargez pas, et prévenez l'office.

    Dans les deux cas, la commande se termine avec le code 1 : la tâche
    s'arrête donc avant de charger le fichier.

---

## Quiz

???+ question "Question 1 (O1) : Le portail affiche le SHA-256 de `LFS_1.0.xml` à côté du lien de téléchargement. Que prouve cette empreinte à elle seule ?"
    **A.** Que l'Office central de statistique a publié le fichier.

    **B.** Que le fichier que vous avez téléchargé est celui que nomme
    l'empreinte, et rien sur qui l'a fait.

    **C.** Que le fichier est du SDMX valide.

    **D.** Que le fichier a été inscrit dans un journal public.

    ??? success "Réponse"
        **B.** N'importe qui peut calculer une empreinte, y compris quelqu'un
        qui a modifié le fichier et l'empreinte affichée à côté. Seule une
        signature lie les octets à une identité.

???+ question "Question 2 (O1) : Que prouve une signature Sigstore, et qu'un identifiant de contenu ne prouve pas ?"
    **A.** Que la structure est du SDMX valide.

    **B.** Que deux fichiers ont le même contenu, dans n'importe quel format.

    **C.** Qu'une identité donnée a publié ces octets exacts, à une heure
    gardée dans un journal public.

    **D.** Que la structure a été reconstruite à partir du fichier DDI.

    ??? success "Réponse"
        **C.** Un identifiant de contenu nomme un contenu : n'importe qui peut
        le calculer. Une signature ne peut être faite que par l'identité qui
        signe, et le journal de transparence enregistre quand. La
        reconstruction (D), c'est ce que vérifient le magasin et la lignée du
        module 10.

???+ question "Question 3 (O2) : Vous signez `LFS_1.0.xml`, puis vous convertissez de nouveau en ligne de commande, sans `--canonical`, vers le même nom de fichier, et vous le publiez. Que se passe-t-il quand un partenaire le vérifie ?"
    **A.** La vérification réussit : l'identifiant de contenu n'a pas changé.

    **B.** Elle échoue avec `Bundle message digest mismatch`.

    **C.** Elle échoue avec `File not found`.

    **D.** Elle réussit, avec un avertissement.

    ??? success "Réponse"
        **B.** Une signature couvre des octets, par leur empreinte SHA-256. Le
        fichier indenté a le même contenu, mais d'autres octets. Signez en
        dernier, et publiez le fichier que vous avez signé.

???+ question "Question 4 (O3) : Quels fichiers écrit `ddi2sdmx sign LFS_1.0.xml LFS_1.0.json` ?"
    **A.** `LFS_1.0.sig`

    **B.** `LFS_1.0.xml.sig` et `LFS_1.0.json.sig`

    **C.** `LFS_1.0.xml.sigstore.json` et `LFS_1.0.json.sigstore.json`

    **D.** Aucun : les signatures sont seulement dans le journal de
    transparence.

    ??? success "Réponse"
        **C.** Chaque fichier reçoit un paquet à côté de lui, qui porte son nom
        suivi de `.sigstore.json`. Le journal contient aussi une entrée, mais
        le partenaire a besoin du paquet pour vérifier le fichier.

???+ question "Question 5 (O3) : Où `ddi2sdmx sign` prend-il l'identité avec laquelle il signe ?"
    **A.** Dans un fichier de clé privée de votre dossier personnel.

    **B.** Dans une connexion par navigateur qu'il ouvre.

    **C.** Dans `DDI2SDMX_SIGSTORE_TOKEN`, ou auprès du système de CI dans
    lequel il s'exécute, comme GitHub Actions avec `id-token: write`.

    **D.** Dans l'agence du fichier de configuration.

    ??? success "Réponse"
        **C.** Il n'y a pas de clé à garder : le jeton d'identité est échangé
        contre un certificat de courte durée. `ddi2sdmx` n'ouvre pas de
        navigateur ; définissez le jeton dans l'environnement, jamais sur la
        ligne de commande ni dans un fichier.

???+ question "Question 6 (O4) : Pourquoi `verify-signature` exige-t-il `--identity` et `--issuer` ?"
    **A.** Pour les envoyer au registre.

    **B.** N'importe qui peut obtenir une signature Sigstore valide ; ce qui
    compte, c'est qu'elle ait été faite par l'identité à laquelle vous faites
    confiance.

    **C.** Pour trouver le paquet.

    **D.** Ils ne sont nécessaires qu'avec `--staging`.

    ??? success "Réponse"
        **B.** Un faussaire peut signer un fichier falsifié avec sa propre
        identité, et cette signature est valide. Seule la vérification de
        l'identité que vous attendez, venant de l'émetteur que vous attendez,
        le détecte.

???+ question "Question 7 (O4) : `verify-signature` affiche `Could not check LFS_1.0.xml: Sigstore's trust root could not be fetched, and checking needs the network (Failed to refresh TUF metadata).` Qu'en concluez-vous ?"
    **A.** Le fichier a été modifié après avoir été signé.

    **B.** Quelqu'un d'autre a signé le fichier.

    **C.** La vérification n'a pas pu joindre Sigstore : le fichier n'a donc
    pas été vérifié.

    **D.** Le paquet manque.

    ??? success "Réponse"
        **C.** La racine de confiance n'a pas pu être téléchargée : c'est un
        problème de réseau, pas un verdict sur le fichier. Un verdict commence
        par `does not hold` : un fichier modifié donne
        `Bundle message digest mismatch`, un autre signataire
        `Certificate's SANs do not match`. Un paquet manquant donne
        `File not found`.

---

## Faites le point

- [ ] Je peux dire ce que prouve une signature, et que ne prouvent ni un
  identifiant de contenu ni l'empreinte d'un fichier. (O1)
- [ ] Je peux calculer l'empreinte SHA-256 que couvre une signature, et écrire
  une version qui peut être signée et reconstruite aux mêmes octets. (O2)
- [ ] Je peux signer les fichiers d'une version avec `ddi2sdmx sign` dans une
  tâche de CI, et nommer le paquet que reçoit chaque fichier. (O3)
- [ ] Je peux vérifier un fichier avec `ddi2sdmx verify-signature --identity
  --issuer`, et dire ce que veulent dire ses messages. (O4)

---

!!! tip "Notes pour l'instructeur"
    - **Préparez la démonstration avant le cours.** La signature demande le
      réseau et une identité, ce qu'une salle de classe a rarement. À
      l'avance, exécutez le flux de travail de la section 3 avec
      `ddi2sdmx sign --staging` dans un dépôt d'essai, et téléchargez
      `LFS_1.0.xml` et son paquet. En classe, ouvrez le paquet, trouvez
      `messageSignature.messageDigest.digest`, et comparez-le avec
      l'empreinte en base64 affichée à la section 2. Si la salle a le réseau,
      vérifiez le fichier en direct avec `verify-signature --staging`, puis
      modifiez un caractère et vérifiez de nouveau.
    - **Erreur fréquente :** le fichier est converti de nouveau après la
      signature, ou une étape ultérieure le réindente. Symptôme :
      `Bundle message digest mismatch` sur un fichier dont le contenu semble
      identique. Signez en dernier ; publiez le fichier que vous avez signé.
    - **Erreur fréquente :** le flux de travail n'a pas la permission
      `id-token: write`. Symptôme : `No identity to sign with (GitHub:
      missing or insufficient OIDC token permissions, ...)`. Ajoutez la
      permission.
    - **Erreur fréquente :** la mauvaise référence Git dans `--identity`, par
      exemple `@refs/heads/main` pour une exécution lancée à partir d'une
      étiquette (*tag*). Symptôme : `Certificate's SANs do not match ...`. Le
      message indique l'identité réelle : lisez-la, et décidez si vous lui
      faites confiance avant de la copier.
    - **Erreur fréquente :** lire `Could not check` comme le signe d'un
      fichier falsifié. C'est le réseau ; et le fichier n'a pas été vérifié,
      il ne doit donc pas être chargé non plus.
    - **Discussion :** l'identité est écrite dans un journal public, pour de
      bon. Votre bureau doit-il signer en tant que personne (une adresse
      courriel) ou en tant que flux de travail ? Qui peut modifier le flux de
      travail, et donc signer au nom du bureau ?
    - **Activité d'approfondissement :** les plus rapides signent le fichier
      de provenance du module 9 en même temps que la structure, comme dans le
      [guide Provenance](../guide/provenance.md#signature), et écrivent les
      commandes `verify-signature` qu'un partenaire lancerait pour les deux.
