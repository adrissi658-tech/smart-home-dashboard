# Novara Smart Home Hub

**Plateforme IoT locale de supervision et de contrôle d'une maison intelligente**

Projet réalisé dans le cadre du module **Cloud Computing & IoT**.

## 1. Présentation du projet

Novara Smart Home Hub est une application IoT conçue pour simuler, superviser et contrôler un environnement de maison intelligente.

La solution repose sur une architecture distribuée composée d'une interface Web, d'un backend Flask, d'une base de données SQLite et d'un système de communication MQTT. L'ensemble des services est déployé à l'aide de Docker Compose.

## 2. Fonctionnalités principales

- Simulation et supervision des équipements domestiques.
- Contrôle des équipements depuis une interface Web.
- Gestion des modes **HOME** et **AWAY**.
- Automatisation de l'éclairage selon le mode de fonctionnement : lampe allumée en HOME et éteinte en AWAY.
- Surveillance de la porte et déclenchement d'une alerte lorsque celle-ci est ouverte en mode AWAY.
- Gestion du chauffage et de la climatisation depuis la section Climate du tableau de bord.
- Modes de gestion climatique **AUTO** et **MANUAL**.
- Consultation de l'historique des événements et des commandes.
- Persistance des données avec SQLite.
- Échange de messages MQTT au format JSON.
- Supervision des flux MQTT avec Node-RED.

## 3. Technologies utilisées

| Composant | Technologies |
|---|---|
| Backend | Python, Flask |
| Frontend | HTML, CSS, JavaScript |
| Communication | MQTT, Paho MQTT |
| Broker MQTT | Eclipse Mosquitto |
| Supervision des flux | Node-RED |
| Base de données | SQLite |
| Serveur Web | Nginx |
| Conteneurisation | Docker, Docker Compose |

## 4. Architecture du système

Le système est organisé autour de plusieurs services :

1. **Frontend :** interface Web permettant de consulter les états des équipements et d'interagir avec le système.
2. **Backend :** application Flask chargée de traiter les requêtes API, de gérer les équipements et d'appliquer les règles d'automatisation.
3. **Mosquitto :** broker MQTT assurant la communication entre les composants.
4. **Node-RED :** outil de supervision et de visualisation des échanges MQTT.
5. **SQLite :** base de données utilisée pour conserver les états, les commandes et les événements.

Le backend communique avec Mosquitto à l'aide d'une connexion MQTT authentifiée. Node-RED utilise le broker pour superviser les messages échangés.

La description détaillée de l'architecture est disponible dans `docs/architecture.md`.

## 5. Installation et exécution

### Prérequis

- Git
- Docker Desktop avec Docker Compose

Aucune installation locale de Python ou de Node.js n'est nécessaire : les dépendances applicatives sont gérées par les conteneurs Docker.

### Cloner le dépôt

```bash
git clone https://github.com/adrissi658-tech/smart-home-dashboard.git
cd smart-home-dashboard
```

### Lancer le projet

```bash
docker compose up --build -d
```

Docker Compose construit les images nécessaires, initialise les services et démarre l'environnement.

### Accès aux services

| Service | Adresse |
|---|---|
| Tableau de bord Novara | http://localhost:8000 |
| API Backend | http://localhost:5000 |
| Interface Node-RED | http://localhost:1880 |
| Broker MQTT | localhost:1883 |

### Arrêter le projet

```bash
docker compose down
```

Cette commande arrête les conteneurs sans supprimer les volumes persistants.

## 6. Automatisation et fonctionnement

### Gestion des modes HOME et AWAY

- **HOME :** la lampe est automatiquement activée.
- **AWAY :** la lampe est automatiquement désactivée.

### Sécurité de la porte

Lorsque le système fonctionne en mode AWAY, l'ouverture de la porte déclenche une alerte de sécurité enregistrée dans les événements du système.

La porte reste contrôlable manuellement afin de permettre la simulation et la vérification du scénario de sécurité.

### Gestion climatique

Le tableau de bord comprend une section dédiée au contrôle climatique :

- Chauffage.
- Climatisation.
- Capteur de température.
- Mode AUTO.
- Mode MANUAL.

En mode AUTO, le système applique les règles de régulation configurées selon la température. En mode MANUAL, l'utilisateur peut contrôler directement les équipements depuis le tableau de bord.

## 7. Communication MQTT

MQTT assure l'échange de messages entre le backend, le broker Mosquitto et Node-RED.

Les messages sont transmis au format JSON et peuvent contenir notamment l'identifiant de l'équipement, un horodatage et son état.

Node-RED permet de visualiser et de superviser les échanges MQTT.

## 8. API Backend

L'API REST permet notamment :

| Méthode | Endpoint | Description |
|---|---|---|
| GET | `/api/devices` | Consulter les états des équipements |
| POST | `/api/devices/<device>` | Envoyer une commande à un équipement |
| GET | `/api/mode` | Consulter le mode de fonctionnement |
| POST | `/api/mode` | Modifier le mode HOME/AWAY |
| GET | `/api/events` | Consulter l'historique |
| GET | `/api/climate` | Consulter les informations climatiques |
| POST | `/api/climate/mode` | Modifier le mode climatique |

## 9. Base de données et persistance

Le projet utilise SQLite pour conserver :

- Les états des équipements.
- Les commandes envoyées.
- Les événements enregistrés.

Le répertoire de la base de données est monté dans Docker afin de préserver les données lors du redémarrage du conteneur Backend.

## 10. Validation du projet

Les vérifications réalisées comprennent notamment :

- Démarrage des services avec Docker Compose.
- Vérification de la disponibilité de l'API Backend.
- Vérification de l'accès au tableau de bord Web.
- Connexion de Node-RED au broker MQTT.
- Vérification du fonctionnement des modes HOME et AWAY.
- Vérification du scénario d'alerte de sécurité.
- Vérification de l'affichage des équipements et des informations climatiques.

## 11. Développeuses

- **Soukayna Adrissi** — [GitHub](https://github.com/adrissi658-tech)
- **Fatima Ez-zahra Bimouhen** — [GitHub](https://github.com/fatimaezahra-bimouhen)

---

**Novara Smart Home Hub — Projet Cloud Computing & IoT**
