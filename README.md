# Kit de visibilité réseau • Gufaca

Ce kit produit des affiches de table, des bannières et des trames de présentation en français et en anglais. La génération n’envoie ni les images ni les coordonnées à un service externe.

> **Deux modes distincts.** Les anciens exemples de ce dépôt présentent **Gufaca**. Ne les publiez pas au nom d’un autre membre : ils peuvent contenir le portrait, les coordonnées et d’anciens textes de Gufaca. Pour vos propres actifs, utilisez le mode membre et validez le résultat avant diffusion.

## Installation

Python 3.9 ou plus récent. Depuis un clone local :

```bash
python3 -m venv .venv
# macOS / Linux
source .venv/bin/activate
# Windows PowerShell : .venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

## Générer vos actifs

Voici un exemple avec une identité et une adresse fictives. Remplacez-les par les vôtres.

```bash
python generate_member_assets.py --member \
  --name "Sam Exemple" --company "Atelier Exemple" \
  --role "Ébéniste" --subtitle "Mobilier sur mesure" \
  --website "https://atelier.example" --out-dir "visuels-atelier"
```

- `--name`, `--company` et un `--out-dir` nouveau ou vide sont obligatoires. Ne mélangez pas les exports de deux membres.
- `--role`, `--subtitle`, `--headline`, `--email`, `--phone` et `--city` sont facultatifs. Publiez seulement les renseignements que vous souhaitez rendre publics.
- `--website` prend une adresse HTTPS complète. Le QR et l’adresse imprimée correspondent à cette valeur, sans site de repli. Sans adresse, aucun QR n’est imprimé.
- `--photo` et `--logo` prennent des images locales que vous avez le droit d’utiliser. Sans fichier, aucun portrait ou logo n’est ajouté.
- Les trames FR/EN se limitent aux renseignements fournis. Ajustez votre offre dans les textes avant de les partager; ne promettez ni délai ni résultat qui n’a pas été convenu.

Le dossier contient trois affiches carrées 2400 × 2400 (PNG et JPEG, 300 ppp), trois bannières 1376 × 768 et leurs miniatures 300 × 180, plus six trames Markdown. Avec une adresse, le fichier `qr-site.png` (600 × 600, 300 ppp) permet aussi d’ajouter le même QR à un autre support : conservez sa bordure blanche et ne l’étirez pas. Avant d’imprimer une série, imprimez un exemplaire à la taille finale, scannez-le avec votre téléphone et vérifiez le nom, les coordonnées et l’adresse complète. Le kit ne vérifie pas que votre site est en ligne.

## Exemples Gufaca

`python generate_member_assets.py --demo --out-dir demo-gufaca` génère les gabarits historiques distincts des visuels de membres. Ne combinez pas `--demo` avec des renseignements de membre.

Les [anciens rendus Gufaca](assets/examples/) sont des archives visuelles, pas des modèles d’identité ni des offres à republier. Les visuels archivés n’ont pas été régénérés.

## Tests

- `python -m unittest -v test_member_edition` vérifie les deux identités fictives, les informations absentes et les formats produits.
- Pour inclure le décodage des QR dans ces tests, installez aussi `zxing-cpp`.
- `python test_kit.py` vérifie le chemin historique Gufaca si ses images de démonstration sont présentes.

Code sous licence [MIT](LICENSE). Cette licence ne donne pas, à elle seule, le droit de réutiliser un portrait, un logo ou les coordonnées d’un autre membre.
