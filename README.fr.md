# hookperch

hookperch vous donne une URL temporaire et montre en direct les requêtes que Stripe, Discord, GitHub ou n'importe quel autre service lui envoie.

[English version](README.md)

![Page d'une URL avec sa liste de requêtes et le JSON mis en forme de l'une d'elles](docs/requests.png)

## Installation

hookperch demande Python 3.11 ou plus récent et [pipx](https://pipx.pypa.io).

```
pipx install git+https://github.com/0qjr/hookperch.git
```

## Utilisation

Lancez le serveur, puis ouvrez <http://127.0.0.1:8000> :

```
hookperch
```

Le bouton crée une URL. Envoyez lui une requête avec curl, depuis bash ou depuis l'invite de commandes Windows :

```
$ curl -i -H "Content-Type: application/json" -d "{\"event\": \"payment\"}" http://127.0.0.1:8000/in/5Y9z-XlMz8Y_Y54tF8TdJgQJqbXYPhM5/orders
HTTP/1.1 200 OK
Server: Werkzeug/3.1.9 Python/3.13.7
Date: Mon, 21 Dec 2026 20:52:54 GMT
Content-Security-Policy: default-src 'none'; sandbox; frame-ancestors 'none'
X-Content-Type-Options: nosniff
Cache-Control: no-store
Content-Type: text/plain; charset=utf-8
Content-Length: 2
Referrer-Policy: no-referrer
X-Frame-Options: DENY
Connection: close

OK
```

La requête apparaît dans la page ouverte sans la recharger, avec sa méthode, son chemin, ses paramètres, ses en-têtes, son corps, son heure et sa taille. Tout chemin ajouté après l'URL est accepté et enregistré.

Depuis la page, vous pouvez :

* lire le JSON mis en forme à côté du corps brut, et télécharger le corps ;
* copier une requête sous forme de commande `curl` pour bash, qui la renvoie à la même URL ;
* choisir la réponse renvoyée : code HTTP, corps en `text/plain` ou `application/json`, délai de 10 secondes au plus ;
* supprimer une requête, ou l'URL avec tout ce qu'elle a reçu.

Un service sur internet ne peut pas joindre `127.0.0.1`. Pour en tester un, hébergez hookperch comme décrit plus bas.

### Deux liens

| Lien | Usage |
|---|---|
| `/in/...` | À donner au service. Il ne fait que recevoir des requêtes. |
| `/view/...` | À garder pour vous. Toute personne qui l'a peut lire et supprimer les requêtes. |

Les deux identifiants sont aléatoires et sans rapport entre eux. Il n'y a pas de compte : l'accueil liste vos URL depuis le stockage de votre navigateur. Si vous perdez le lien `/view/...`, les requêtes ne peuvent plus être lues.

N'utilisez que des données de test. Les requêtes reçues contiennent souvent des signatures ou des tokens, et elles sont gardées telles quelles jusqu'à leur suppression.

## Configuration

Toutes les variables sont facultatives. Elles sont listées dans `.env.example`, mais ce fichier n'est pas chargé automatiquement.

| Variable | Défaut | Rôle |
|---|---|---|
| `HOOKPERCH_DATABASE` | `hookperch.db` | Chemin du fichier SQLite |
| `HOOKPERCH_PROXY_COUNT` | `0` | Nombre de proxys de confiance devant l'application, 5 au plus |
| `HOOKPERCH_REQUESTS_PER_MINUTE` | `60` | Requêtes acceptées par minute depuis une adresse IP |
| `HOOKPERCH_URLS_PER_HOUR` | `10` | URL qu'une adresse IP peut créer par heure |
| `HOOKPERCH_LANGUAGE` | langue du système | `en` ou `fr`, quand le navigateur ne demande ni l'une ni l'autre |

`hookperch --help` liste les options `--host`, `--port`, `--lang` et `--debug`. La langue et le thème se changent en bas de chaque page.

### Production

Sous Linux, dans un environnement virtuel où hookperch est installé :

```
gunicorn hookperch.wsgi:application --workers 1 --threads 64
```

Gardez un seul worker : le direct et les limites de débit sont tenus dans la mémoire du processus. Gardez 64 threads : les pages ouvertes en utilisent 40 au plus et les réponses retardées 10 au plus, ce qui en laisse 14 pour la réception.

Derrière un proxy HTTPS, mettez `HOOKPERCH_PROXY_COUNT` à 1. Les limites de débit s'appliquent alors à l'adresse de l'expéditeur et non à celle du proxy. Laissez 0 sans proxy, sinon les expéditeurs pourraient choisir leur adresse. Le proxy doit transmettre l'en-tête `Host` d'origine.

### Railway

Le dépôt contient un `Dockerfile` et un `railway.json`.

1. Créez un projet depuis votre copie du dépôt.
2. Ajoutez un volume au service, avec `/data` comme chemin de montage. Sans volume, les URL sont perdues à chaque déploiement.
3. Mettez `HOOKPERCH_DATABASE` à `/data/hookperch.db` et `HOOKPERCH_PROXY_COUNT` à `1`.
4. Générez un domaine public dans les réglages réseau.

Gardez une seule réplique.

## Limites connues

* Une URL expire après 24 heures. Elle est effacée de la base au plus une minute après, si le serveur tourne.
* Une requête de plus de 256 Ko, adresse et en-têtes compris, est refusée avec le code 413 et n'est pas enregistrée.
* Chaque URL garde ses 100 dernières requêtes, donc 25 Mo au plus. Un serveur accepte 1000 URL actives.
* 40 pages peuvent être en direct en même temps, 5 par adresse IP. Les autres se mettent à jour toutes les 5 secondes.
* 10 réponses peuvent être retardées en même temps. Au-delà, la réponse part sans délai.
* Un service peut abandonner la requête si le délai dépasse sa propre limite d'attente.
* Un corps binaire ne peut pas être copié en commande `curl`, seulement téléchargé.
* La limite de débit compte toutes les URL ensemble pour une adresse IP. Les adresses IPv6 sont regroupées par réseau /64.
* Toute personne qui peut ouvrir le site peut créer une URL. Placez le derrière votre propre contrôle d'accès s'il doit rester privé.

## Développement

```
python -m venv .venv
.venv/bin/pip install -e ".[dev]"
.venv/bin/ruff check .
.venv/bin/pytest
```

Sous Windows, remplacez `.venv/bin/` par `.venv\Scripts\`.

## Licence

[MIT](LICENSE)
