# SAÉ 5 - Outil de gestion commerciale des Jardins de Cocagne

[![Vérifications du projet](https://github.com/TimotheBelcour/SAE5-Belcour-Kaba/actions/workflows/verification.yml/badge.svg)](https://github.com/TimotheBelcour/SAE5-Belcour-Kaba/actions/workflows/verification.yml)

Projet de SAÉ 5 du BUT Informatique (3e année), IUT de Saint-Dié-des-Vosges - Université de Lorraine, année 2026-2027.

**Binôme** : Timothé Belcour et Abdoulaye Kaba. Chaque rendu est réalisé à deux, avec un pilote par rendu.

**Jeu de rôle** : développeurs juniors de Software Architecture Évolutions, une entreprise de services du numérique fictive, nous réalisons pour le Réseau Cocagne une partie de son futur outil de gestion : le socle technique, le module de composition des paniers avec reconnaissance des légumes par IA et la visite virtuelle du jardin.

**Suivi du projet** : [tableau Trello « SAÉ 5 - Belcour Kaba »](https://trello.com/b/7u7PKu88)

## Tester l'application

Le parcours de test est le suivant : [récupérer le dépôt](#récupérer-le-dépôt),
[démarrer en développement](#lancer-lapplication-avec-docker) ou
[démarrer en production avec l'image publiée](#tester-limage-de-production-sans-construction), puis suivre les
[scénarios de test](#scénarios-de-test-pour-lévaluation).
En cas de blocage, consulter le [dépannage](#dépannage).

À cette étape, on peut tester la page d'accueil, la connexion à l'administration et
la gestion des unités et des produits, l'enregistrement des entrées de stock et la
saisie manuelle des compositions de paniers.
Les sorties et le calcul du stock disponible, la composition automatique, la
reconnaissance par IA et la visite virtuelle restent à développer.

## Récupérer le dépôt

Installer Git, puis ouvrir un terminal dans le dossier où placer le projet :

```bash
git clone https://github.com/TimotheBelcour/SAE5-Belcour-Kaba.git
cd SAE5-Belcour-Kaba
```

`main` contient les fonctionnalités déjà fusionnées, dont le catalogue et les entrées
de stock.
Pour une copie déjà présente, se placer sur la branche à tester puis lancer
`git pull --ff-only`, après avoir conservé son éventuel travail local.

## Rendus

| Rendu | Document | État |
|---|---|---|
| 1 - Analyse comparative | [Rapport en anglais](rendus/rendu1-analyse-comparative/SAE5_Benchmark_Report_Belcour_Kaba.pdf) | Rapport rendu le 22/09/2026 ; oral le 19/10/2026 |
| 3 - Proposition technique | [Diaporama](rendus/rendu3-proposition-technique/Belcour_Kaba_Rendu3_PropositionTechnique.pdf) | Rendu le 15/10/2026 |
| 4 - Proposition financière | [Devis](rendus/rendu4-proposition-financiere/Belcour_Kaba_Rendu4_PropositionFinanciere.pdf) | Rendu le 30/10/2026 |
| 6 - Base de données | [MCD](rendus/rendu6-modelisation-bdd/Belcour_Kaba_Rendu6_ModelisationBDD.pdf) | PDF publié |
| 7 - Environnement de développement | Ce dépôt (branches, Docker, CI) et un document d'explication (à venir) | En cours, à rendre vers le 25/01/2027 |

## Organisation du dépôt

```text
.
├── app/                 application Django et dépendances Python
├── docker/              Dockerfile Django, configuration Caddy et préparation des secrets
├── compose.yaml         services communs : Django, PostgreSQL/PostGIS et Caddy
├── compose.override.yaml réglages de développement, chargés automatiquement
├── .env.example         variables à copier dans .env
├── .github/             modèle de pull request et vérifications GitHub Actions
├── rendus/              documents rendus (PDF), un dossier par rendu
├── CONTRIBUTING.md      nos règles de travail : branches, commits, pull requests
└── README.md
```

- **Code et configuration** : publiés, pour que le dépôt soit utilisable et vérifiable par tous.
- **Documents** : seuls les PDF rendus sont publiés. Les fichiers de travail (Word, PowerPoint, Excel, brouillons) restent en local : voir `.gitignore`.
- **Secrets** : les valeurs restent dans `secrets/`, ignoré par Git. `.env` contient les réglages du poste et les chemins des fichiers.

## Lancer l'application avec Docker

Prérequis : Docker Desktop démarré, en mode conteneurs Linux, ou Docker Engine avec
le plugin Compose sous Linux. Docker Compose 2.24.4 minimum est nécessaire pour
remplacer les ports avec `!override`. Il faut aussi une connexion Internet pour
récupérer les images et les dépendances, et un navigateur pour tester l'application.
Python et PostgreSQL sont exécutés dans Docker et n'ont pas besoin d'être installés
sur le poste.

Avant de commencer, vérifier que les deux commandes suivantes fonctionnent et que
`docker version` affiche bien une partie **Server** :

```bash
docker version
docker compose version
```

Toutes les commandes suivantes se lancent à la racine du dépôt.

1. Préparer `.env` et les trois fichiers secrets avec Docker :

   Windows (PowerShell) :
   ```powershell
   docker run --rm -v "${PWD}:/projet" -w /projet python:3.13-slim-bookworm sh docker/initialiser-secrets.sh
   ```

   Mac / Linux (les fichiers créés appartiennent à l'utilisateur du poste) :
   ```bash
   docker run --rm --user "$(id -u):$(id -g)" -v "${PWD}:/projet" -w /projet python:3.13-slim-bookworm sh docker/initialiser-secrets.sh
   ```

   Le script crée `.env` depuis `.env.example` si nécessaire. Il génère les secrets manquants et conserve les fichiers déjà remplis. Si l'ancien `.env` contient encore les mots de passe, il les déplace dans les fichiers sans changer leurs valeurs, puis retire ces variables de `.env`. Cela conserve notamment l'accès à une base déjà créée.

2. Définir le mot de passe `sae5` du compte de démonstration imposé par la consigne.
   Le nom du compte reste `admin` dans `.env`.

   Windows (PowerShell) :
   ```powershell
   Set-Content -LiteralPath secrets/django_superuser_password.txt -Value 'sae5' -Encoding ascii
   ```

   Mac / Linux :
   ```bash
   printf '%s\n' 'sae5' > secrets/django_superuser_password.txt
   ```

   Ce réglage sert à la création du compte à l'étape 4. Il ne change pas le mot de
   passe d'un compte qui existe déjà. Le dossier `secrets/` reste sur le poste et
   ne doit jamais être publié.

3. Vérifier la configuration puis démarrer les services :
   ```bash
   docker compose config --quiet
   docker compose up --build -d
   docker compose logs -f web
   ```
   Le service `dependances` installe les outils Python dans un volume puis s'arrête. Django attend que cette installation soit terminée et que PostgreSQL soit prêt, puis applique les migrations et récupère les fichiers statiques.

   Quand le serveur est prêt, ouvrir http://localhost:8000. L'administration est sur http://localhost:8000/admin/. `Ctrl+C` quitte les logs en laissant les services démarrés.

   Au premier démarrage, attendre la fin de l'installation des dépendances et le
   message de démarrage du serveur Django. `docker compose ps -a` doit montrer
   `web` et `proxy` en cours d'exécution, `db` en bonne santé (`healthy`) et
   `dependances` terminé avec le code `0` : cet arrêt est normal.

4. Créer le compte d'administration une seule fois :
   ```bash
   docker compose exec web python manage.py creer_admin --noinput
   ```
   Se connecter avec `admin` et `sae5`.

   | Accès local par défaut | Utilisation |
   |---|---|
   | http://localhost:8000/ | Page d'accueil publique |
   | http://localhost:8000/admin/ | Administration, identifiant `admin`, mot de passe `sae5` |
   | http://localhost:8000/admin/catalogue/unite/ | Liste des unités après connexion |
   | http://localhost:8000/admin/catalogue/produit/ | Liste des produits après connexion |

   Si `HTTP_PORT` a été modifié dans `.env`, remplacer `8000` dans ces adresses.
   Sur une nouvelle installation, les listes du catalogue sont vides : utiliser
   les données d'essai ci-dessous pour les remplir.

## Secrets Docker

| Fichier sur le poste | Disponible dans le conteneur | Services autorisés |
|---|---|---|
| `secrets/django_secret_key.txt` | `/run/secrets/django_secret_key` | Django |
| `secrets/postgres_password.txt` | `/run/secrets/postgres_password` | PostgreSQL et Django |
| `secrets/django_superuser_password.txt` | `/run/secrets/django_superuser_password` | Django, pour créer le compte de démonstration |

Compose monte ces fichiers en lecture seule. La configuration des conteneurs contient leurs chemins via les variables `*_FILE`, et non leurs valeurs. Django lit les fichiers au démarrage ; PostgreSQL utilise le mécanisme `POSTGRES_PASSWORD_FILE` de son image.

La commande `creer_admin --noinput` adapte la création du compte Django au fichier secret. Elle utilise le mot de passe seulement pendant cette commande. Elle ne modifie pas un compte qui existe déjà.

Les chemins relatifs indiqués dans `.env` partent de la racine du dépôt. Pour un lancement Python sans Docker, les variables classiques restent acceptées, mais une valeur et sa variante `*_FILE` ne peuvent pas être définies en même temps.

Avec Docker Compose local, les fichiers restent en clair sur le poste : ce mécanisme ne les chiffre pas. Ils sont exclus de Git et de l'image Docker. Relancer l'outil d'initialisation ne change pas les secrets existants. Une modification du fichier de mot de passe PostgreSQL ne change pas celui d'une base déjà initialisée.

## Catalogue des produits

Dans l'administration Django, la rubrique **Catalogue et stocks** permet de gérer les
**Unités** et les **Produits**. Créer d'abord les unités utiles au Jardin (par exemple
`kg`, `pièce`, `botte`), puis les produits avec leur type, leur unité, leur prix et leur marge.

Le prix est enregistré en euros et la marge en pourcentage, avec deux décimales.
L'image est renseignée par une URL facultative. Les produits peuvent être marqués bio
ou inactifs ; la liste propose une recherche par nom et des filtres.

Les prix et les marges négatifs sont refusés par les formulaires et par PostgreSQL.
Une unité utilisée par un produit ne peut pas être supprimée. Les entrées de stock
permettent de noter les récoltes et achats ; le stock disponible n'est pas encore calculé.

## Entrées de stock

Dans **Catalogue et stocks → Entrées de stock**, ajouter une entrée en choisissant
un produit, une date, une quantité strictement positive et une origine (récolte ou achat).
La quantité est exprimée dans l'unité du produit, avec jusqu'à trois décimales.
Les entrées peuvent être recherchées par produit et filtrées par date ou origine.
Dans la liste des produits, la colonne « Total des entrées » additionne toutes les
entrées enregistrées pour chaque produit, dans son unité. Un produit sans entrée
affiche zéro. Ce total ne tient pas compte des sorties et ne représente donc pas
le stock disponible.

Pour tester : créer une entrée de `2.375` kg de carottes issue d'une récolte,
puis une entrée de `1.250` kg issue d'un achat. La liste des produits affiche
`3.625` comme total des entrées de carottes. Une quantité nulle ou négative est
refusée. Un produit associé à une entrée ne peut pas être supprimé.
Dans l'administration, son unité ne peut plus être modifiée tant qu'il possède des
entrées, afin d'éviter de changer le sens des quantités déjà saisies.
Les entrées sont modifiables et supprimables dans cette première version ; les sorties,
les corrections d'inventaire, les réservations et le solde de stock restent à définir
avec le binôme avant d'être implémentés.

Le [parcours de test](#scénarios-de-test-pour-lévaluation) ci-dessous donne les données
à saisir et les résultats attendus pour chaque manipulation.

## Composition manuelle des paniers

Dans l'administration, créer d'abord une **production** avec une date de livraison
et, si souhaité, un mot du panier. Une seule production est autorisée par date.
Dans **Compositions de paniers**, choisir cette production et un produit de type
« Panier ou lot », puis ajouter les fruits et légumes du panier avec leur quantité
pour un panier. La quantité est exprimée dans l'unité de chaque produit.
Après l'enregistrement, l'unité apparaît à côté de la quantité dans la composition.
Dans la liste des compositions, utiliser les liens de date pour retrouver celles
d'une année, d'un mois ou d'un jour de livraison. La recherche permet aussi de
retrouver un panier par son nom.

Une composition peut être enregistrée sans produit pendant sa préparation. Elle
reste modifiable et supprimable. Pour une même date, chaque panier ne peut avoir
qu'une composition, et un fruit ou légume ne peut y apparaître qu'une fois.
Les quantités nulles ou négatives sont refusées. Un produit utilisé dans une
composition ne peut pas être supprimé ; son type et, pour un ingrédient, son unité
ne peuvent pas être modifiés dans l'administration.

Après l'enregistrement, une valeur indicative s'affiche sur la composition : elle
additionne, pour un panier, les quantités enregistrées multipliées par les prix
actuels des produits du catalogue. Le total est arrondi au centime. Il change si
les prix du catalogue changent et ne tient pas compte des modifications non encore
enregistrées. C'est une indication, pas un prix cible validé.

Cette première étape ne vérifie pas les stocks et ne déduit aucune quantité. Le
calcul du prix cible, la validation et la composition automatique restent à définir
avec le binôme.

### Simuler une préparation

Ouvrir une composition enregistrée et cliquer sur **Simuler les quantités** en haut
de la page. Saisir le nombre de paniers à préparer, puis cliquer sur **Calculer**.
Le résultat multiplie la quantité de chaque produit dans un panier par ce nombre.
Par exemple, pour `1.250` kg de carottes par panier et `4` paniers, il affiche
`5.000` kg de carottes à préparer.

Le nombre saisi sert uniquement à la simulation : il n'est pas enregistré et ne
provient pas encore des abonnements. Le résultat utilise la composition enregistrée,
ne vérifie pas la disponibilité et ne modifie pas les stocks.

## Scénarios de test pour l'évaluation

### Préparer les données d'essai

Se connecter à l'administration avec `admin` et `sae5`, puis ouvrir la rubrique
**Catalogue et stocks**. Créer les unités `kg` et `pièce` si elles n'existent pas.
Ajouter ensuite ces deux produits fictifs :

| Champ | Premier produit | Deuxième produit |
|---|---|---|
| Nom | Carottes de test | Panier de test |
| Type de produit | Fruit ou légume | Panier ou lot |
| Unité | kg | pièce |
| Prix (€) | 2.35 | 13.80 |
| Marge (%) | 40.00 | 40.00 |
| Bio | Coché | Décoché |
| Actif | Coché | Coché |
| Description et lien de l'image | Facultatifs, peuvent rester vides | Facultatifs, peuvent rester vides |

Cliquer sur **Enregistrer** après chaque création. Le prix correspond à l'unité
choisie. Selon le navigateur, les décimales peuvent s'afficher avec une virgule.

### Vérifier le comportement

| Test | Manipulation | Résultat attendu |
|---|---|---|
| Accueil public | Ouvrir `/` sans connexion | La page d'accueil s'affiche avec la mention « Application en construction ». |
| Accès protégé | Ouvrir `/admin/catalogue/produit/` dans une fenêtre privée, sans connexion | La page de connexion est demandée. |
| Création | Enregistrer les unités et les deux produits ci-dessus | Les produits apparaissent dans la liste avec leur unité et leur prix. |
| Modification | Ouvrir « Carottes de test », remplacer le prix par `3.10`, enregistrer puis rouvrir la fiche | Le nouveau prix est conservé. |
| Prix négatif | Essayer d'enregistrer un prix de `-1` | Une erreur est affichée et la valeur négative n'est pas enregistrée. Remettre un prix valide pour continuer. |
| Marge négative | Essayer d'enregistrer une marge de `-1` | Une erreur est affichée et la valeur négative n'est pas enregistrée. |
| Recherche et filtres | Rechercher « Carottes », puis essayer les filtres de type, d'unité et de bio | Seuls les produits correspondant aux critères restent affichés. Effacer les critères entre les essais. |
| Produit inactif | Décocher « Actif » sur « Panier de test », enregistrer et filtrer sur les produits inactifs | Le panier reste enregistré et apparaît avec le filtre « Actif : Non ». |
| Unité déjà utilisée | Essayer de supprimer `kg` alors que « Carottes de test » l'utilise | La suppression est bloquée et le produit est conservé. |
| Doublon d'unité | Essayer de créer une autre unité avec le libellé exact `kg` | Le doublon est refusé. |
| Entrées de stock | Sur une base de test sans entrée pour « Carottes de test », ajouter une entrée de `2.375` kg, origine « Récolte », puis une entrée de `1.250` kg, origine « Achat » | Les deux entrées apparaissent dans la liste. La colonne « Total des entrées » du produit affiche `3.625` ; l'unité figure dans une autre colonne. |
| Quantité invalide | Essayer d'ajouter une entrée de stock avec une quantité de `0` ou de `-1` | Une erreur est affichée et l'entrée n'est pas enregistrée. |
| Produit avec des entrées | Essayer de supprimer « Carottes de test » ou de remplacer son unité par `pièce` | L'administration bloque ces actions tant que le produit possède des entrées. |
| Composition manuelle | Créer une production à une date libre. Dans « Compositions de paniers », choisir cette production et « Panier de test », puis ajouter `1.250` kg de « Carottes de test » et enregistrer. | La composition et sa ligne apparaissent dans l'administration. |
| Valeur indicative | Pour cette composition, régler le prix des carottes à `3.10` €/kg, puis rouvrir la composition. | La valeur indicative est de `3,88 €` pour `1.250` kg, arrondie au centime. |
| Simulation des quantités | Dans cette composition, cliquer sur « Simuler les quantités » et saisir `4` paniers. | Les carottes apparaissent avec une quantité à préparer de `5.000` kg. Le stock reste inchangé. |
| Composition invalide | Dans cette composition, essayer une quantité nulle ou ajouter une deuxième ligne pour « Carottes de test ». | L'administration refuse l'enregistrement. |

Le total des entrées ne correspond pas au stock disponible : les sorties ne sont
pas encore prises en compte.

### Vérifier la conservation des données

Après avoir enregistré les produits, arrêter puis relancer le projet :

```bash
docker compose down
docker compose up --build -d
```

Ces deux commandes sont pour le mode développement. En mode production, utiliser :

```bash
docker compose -f compose.yaml down
docker compose -f compose.yaml up -d --no-build
```

Attendre le démarrage de Django et rouvrir l'administration. Le compte, les unités
et les produits doivent être toujours présents. Il n'est pas nécessaire de recréer
le compte administrateur : `down` conserve les volumes PostgreSQL.

### Lancer les vérifications automatiques

Avec les services de développement démarrés, exécuter depuis la racine du dépôt :

```bash
docker compose exec web python manage.py check
docker compose exec web python manage.py migrate --check
docker compose exec web python manage.py makemigrations --check --dry-run
docker compose exec web python manage.py test --noinput
docker compose exec web ruff check --no-cache .
docker compose exec web ruff format --no-cache --check .
```

Résultats attendus : aucun problème dans `check`, aucune migration à appliquer ou à
créer, `OK` pour les tests, puis aucune erreur Ruff ni fichier à reformater.
Les tests utilisent une base PostgreSQL de test séparée, créée puis supprimée par Django.

En mode production, ajouter `-f compose.yaml` après `docker compose` dans les
commandes Django. Ruff fait partie des dépendances de développement et n'est pas
installé dans l'image de production.

Pour lancer uniquement les tests du catalogue :

```bash
docker compose exec web python manage.py test catalogue --noinput
```

## Services et données

| Service | Rôle |
|---|---|
| `db` | PostgreSQL 17 avec PostGIS 3.7 pour les futures données géographiques |
| `web` | Application Django 5.2, avec rechargement automatique en développement |
| `proxy` | Caddy : seul point d'entrée HTTP, avec les fichiers statiques de l'administration |
| `dependances` | Installation ponctuelle des dépendances de développement |

Le code est monté depuis `app/` : les changements Python sont pris en compte sans reconstruire l'image. Après une modification des dépendances, relancer `docker compose up --build -d`.

PostgreSQL n'est pas exposé sur le poste. Django le joint via `db:5432` sur le réseau interne. Les données sont conservées dans le volume `postgres_data`, y compris après `docker compose down`. Modifier `secrets/postgres_password.txt` ne change pas le mot de passe d'une base déjà initialisée.

L'image PostGIS est exécutée en `linux/amd64`. Sur les Mac Apple Silicon, Docker Desktop utilise l'émulation pour ce service, ce qui peut rendre son premier démarrage plus lent. Django et Caddy utilisent l'architecture du poste.

PostGIS est activé dans la base, mais Django utilise pour l'instant son moteur PostgreSQL classique. GeoDjango sera ajouté si des modèles géographiques sont nécessaires.

## Commandes utiles

Les commandes de contrôle sont regroupées dans la section
[Lancer les vérifications automatiques](#lancer-les-vérifications-automatiques).

```bash
# Voir l'état des services et leurs logs
docker compose ps -a
docker compose logs -f web db

# Préparer et appliquer une évolution des modèles
docker compose exec web python manage.py makemigrations
docker compose exec web python manage.py migrate

# Ouvrir une session SQL dans la base
docker compose exec db sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB"'

# Arrêter les services en gardant les données
docker compose down
```

## Dépannage

Les commandes du tableau ci-dessous utilisent le mode développement. Pour le mode
production, ajouter `-f compose.yaml` après `docker compose` et utiliser `up -d --no-build`.

| Problème | Vérification ou solution |
|---|---|
| Docker ne répond pas, erreur de connexion au moteur | Démarrer Docker Desktop, vérifier le mode conteneurs Linux, puis relancer `docker version`. |
| Erreur sur `!override` | Vérifier `docker compose version` et utiliser Compose 2.24.4 minimum. La commande attendue est `docker compose`, avec un espace. |
| Port 8000 déjà utilisé | Dans `.env`, remplacer `HTTP_PORT=8000` par `HTTP_PORT=8001`, relancer `docker compose up -d`, puis ouvrir http://localhost:8001/admin/. |
| Fichier secret absent | Refaire l'étape de préparation des secrets avant de démarrer les services. |
| `web` n'est pas encore démarré ou le site ne répond pas | Exécuter `docker compose ps -a` puis `docker compose logs --tail 100 dependances web db proxy`. Attendre l'installation des dépendances ; vérifier aussi la connexion Internet. |
| `dependances` est à l'état `Exited (0)` | C'est normal : ce service s'arrête après une installation réussie. |
| Le compte `admin` existe déjà | Passer l'étape `creer_admin`. Si son mot de passe est inconnu, suivre la réinitialisation du compte de démonstration ci-dessous. |
| La connexion `admin` / `sae5` échoue | Vérifier que le fichier du mot de passe contient seulement `sae5`. Pour un compte déjà créé, suivre la réinitialisation ci-dessous : modifier le fichier secret seul ne change pas le compte en base. |
| La rubrique du catalogue n'apparaît pas | Vérifier que la branche `main` est à jour avec `git branch --show-current` et `git pull --ff-only`. Relancer ensuite `docker compose up --build -d`. |
| Erreur « relation catalogue_produit does not exist » | Appliquer les migrations avec `docker compose exec web python manage.py migrate --noinput`. |
| Une erreur d'authentification PostgreSQL apparaît après un changement de secret | Le fichier doit contenir le mot de passe de la base existante. Le script d'initialisation conserve les valeurs présentes ; changer un fichier seul ne change pas le mot de passe en base. |

### Réinitialiser le compte de démonstration existant

Si le compte `admin` existe mais que la connexion échoue, remettre `sae5` dans
`secrets/django_superuser_password.txt` avec la commande de l'étape 2, puis exécuter :

```bash
docker compose exec web python manage.py shell -c "from django.contrib.auth import get_user_model; from config.environnement import lire_secret; compte = get_user_model().objects.get(username='admin'); compte.set_password(lire_secret('DJANGO_SUPERUSER_PASSWORD')); compte.save(update_fields=['password'])"
```

Cette commande remplace le mot de passe du compte local `admin` par celui du fichier
secret. Elle permet de retrouver les identifiants `admin` / `sae5` de la démonstration,
alors que la commande interactive `changepassword` refuse ce mot de passe court.

## Vérifications automatiques sur GitHub

Le workflow `.github/workflows/verification.yml` s'exécute sur les pull requests vers `main`, puis après chaque push sur `main`. Les résultats sont visibles dans l'onglet **Actions** du dépôt et dans les vérifications de la pull request.

La CI utilise les mêmes services Docker et le même outil d'initialisation qu'en local. Elle génère ses propres fichiers secrets temporaires : aucun secret du poste ou de production n'est nécessaire.

À chaque lancement, elle vérifie :

- les deux configurations Compose et le démarrage du site via Caddy ;
- la configuration Django, les migrations appliquées et les migrations oubliées ;
- les tests Django sur PostgreSQL ;
- les erreurs Python et la mise en forme avec Ruff ;
- la construction de l'image Gunicorn et le chargement de sa configuration ;
- le démarrage sans construction de l'image de production, les migrations, les fichiers statiques et le compte de démonstration.

Après un push sur `main`, si ces vérifications réussissent, le job **Publier l'image
de production** construit et publie l'image sur GitHub Container Registry. La
version `latest` correspond à la dernière publication réussie ; une autre étiquette
`sha-<commit>` permet de retrouver une version précise.

Si une étape échoue, la CI affiche les logs des services pour aider à comprendre le problème. Les conteneurs et les volumes de test sont ensuite supprimés sur le runner GitHub. Les données de développement restent sur le poste.

Avant de fusionner une PR, attendre que **Django, Ruff et Docker** soit vert. Si le contrôle échoue, ouvrir son détail dans GitHub, corriger sur la même branche et pousser le nouveau commit. Une nouvelle vérification est alors lancée automatiquement.

## Tester l'image de production sans construction

Ce mode utilise `compose.yaml` seul : Django fonctionne avec Gunicorn et
`DJANGO_DEBUG=False`. Son code est inclus dans l'image publiée ; aucun dossier de
code source n'est monté dans le conteneur Django. Le dépôt fournit les fichiers
Compose, la configuration de Caddy et le script d'initialisation.

1. Récupérer `main`, puis préparer `.env` et les secrets avec les étapes 1 et 2 de
   [Lancer l'application avec Docker](#lancer-lapplication-avec-docker).
   Elles créent le compte de démonstration `admin` / `sae5` à l'étape 4 ci-dessous.
   L'initialisation utilise une image Python existante : elle ne construit pas
   l'image de l'application.

2. Dans `.env`, choisir des ports libres pour le poste qui teste :

   ```dotenv
   HTTP_PORT=8000
   HTTPS_PORT=8443
   SITE_ADDRESS=:80
   DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1
   DJANGO_IMAGE=ghcr.io/timothebelcour/sae5-belcour-kaba:latest
   ```

   `HTTP_PORT` est utilisé dans les deux modes. `HTTPS_PORT` est exposé seulement
   avec `compose.yaml` seul. Avec `SITE_ADDRESS=:80`, ce parcours de test utilise
   HTTP sur `HTTP_PORT` ; le port HTTPS reste exposé mais n'est pas utilisé.
   Le port PostgreSQL `5432` est interne au réseau Docker et n'est pas publié sur
   le poste. Si plusieurs projets utilisent Docker, chacun doit choisir ses propres
   ports hôte.

3. Télécharger les images publiées et préparer la base et les fichiers statiques :

   ```bash
   docker compose -f compose.yaml pull
   docker compose -f compose.yaml up -d --wait db
   docker compose -f compose.yaml run --rm --no-deps web python manage.py migrate --noinput
   docker compose -f compose.yaml run --rm --no-deps web python manage.py collectstatic --noinput
   ```

4. Sur une base neuve, créer une fois le compte `admin` :

   ```bash
   docker compose -f compose.yaml run --rm --no-deps web python manage.py creer_admin --noinput
   ```

   Si le compte existe déjà, conserver son mot de passe ou suivre la section
   [Réinitialiser le compte de démonstration existant](#réinitialiser-le-compte-de-démonstration-existant)
   en ajoutant `-f compose.yaml` après `docker compose` dans sa commande.

5. Démarrer les services sans construire d'image :

   ```bash
   docker compose -f compose.yaml up -d --no-build
   docker compose -f compose.yaml ps -a
   ```

   Ouvrir `http://localhost:8000/` et `http://localhost:8000/admin/`, en remplaçant
   `8000` par `HTTP_PORT` si nécessaire. Les [scénarios de test](#scénarios-de-test-pour-lévaluation)
   s'appliquent aux deux modes. Pour suivre les logs ou arrêter le mode production :

   ```bash
   docker compose -f compose.yaml logs -f web db proxy
   docker compose -f compose.yaml down
   ```

   `Ctrl+C` quitte les logs. `down` conserve les données PostgreSQL dans le volume.
   Pour actualiser l'image publiée, relancer `docker compose -f compose.yaml pull`,
   les migrations, `collectstatic`, puis `docker compose -f compose.yaml up -d --no-build`.

Le package GitHub doit être **public** pour que le professeur télécharge l'image
sans compte. La première publication du registre peut être privée par défaut : le
propriétaire doit vérifier sa visibilité dans les paramètres du package après le
premier workflow réussi. Une erreur `denied` ou `unauthorized` lors de `pull` doit
d'abord faire vérifier cette visibilité et l'adresse `DJANGO_IMAGE`.

Ce parcours sert à tester localement l'image de production en HTTP. Pour un vrai
déploiement, il faut définir un domaine, `SITE_ADDRESS`, `DJANGO_ALLOWED_HOSTS`,
des secrets propres et l'accès HTTPS adapté ; un port HTTPS hôte non standard doit
aussi être pris en compte dans l'adresse utilisée par les clients.

## Contribuer

Toute modification passe par une branche et une pull request : voir [CONTRIBUTING.md](CONTRIBUTING.md).
