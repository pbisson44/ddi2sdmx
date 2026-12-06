# Fichiers de source non fiable

Comment ddi2sdmx se protège des fichiers hostiles ou énormes, et comment resserrer ces limites.

Un fichier dont le DOCTYPE déclare des entités XML est refusé avec le code de
sortie 1 : ddi2sdmx ne développe jamais les entités, le texte qu'elles
remplacent serait donc perdu, et les fichiers DDI n'en ont jamais besoin. Un
DOCTYPE qui ne fait que nommer une DTD externe est lu comme s'il n'était pas
là ; la DTD n'est jamais chargée. Chaque fichier est analysé sans DTD ni accès
réseau, avec une profondeur limitée à 256 niveaux et des textes limités à
10 Mo. En plus :

- les fichiers de plus de `--max-input-mb` (clé `max_input_mb`, défaut 2048)
  sont refusés avant l'analyse, et la lecture s'arrête après `--max-objects`
  (clé `max_objects`) objets DDI (défaut 10 000 000 : variables, listes de
  codes, questions...) ;
- `--sandbox` (clé `sandbox`) analyse dans un processus séparé qui peut utiliser
  au plus `--sandbox-memory-mb` (clé `sandbox_memory_mb`, défaut 4096) de
  mémoire et `--sandbox-cpu-seconds` (clé `sandbox_cpu_seconds`, défaut 600) de
  temps de calcul, ne peut écrire dans aucun fichier, et renvoie du
  JSON simple (jamais `pickle`) : même un défaut de l'analyseur déclenché par un
  fichier hostile ne peut pas atteindre le processus principal. Il faut Linux ou
  macOS, et le coût est presque nul : la série de démonstration de 66 Mo se
  convertit dans les mêmes 2 s.

`inspect` prend `--sandbox` et les mêmes options de limite : un fichier peut
donc être examiné sous les limites de sa conversion. L'erreur de chaque limite
dit comment la relever : l'option, la clé de configuration et le champ
d'`InputLimits`. Ici, avec une limite bien trop basse pour le `LFS.xml` du
cours :

<!-- docs-test: exit 1 -->

```console
$ ddi2sdmx inspect LFS.xml --sandbox --max-objects 10
The input has more than 10 DDI objects, over the input limit. If the file is trusted, raise the limit: --max-objects, max_objects in a config file, or InputLimits(max_objects=...) in Python.
```

En Python : `convert(..., sandbox=True, limits=InputLimits(max_objects=...))`,
et `inspect_file(..., sandbox=True, limits=...)`.
