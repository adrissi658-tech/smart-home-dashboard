
# Smart Home Dashboard

Un système IoT de surveillance et de contrôle d'une maison intelligente, développé dans le cadre du module **Cloud Computing & IoT**.

## 1. Présentation du projet

Smart Home Dashboard est une plateforme IoT locale conçue pour simuler, surveiller et contrôler un environnement de maison intelligente.

Le système connecte des objets connectés virtuels à un broker MQTT, traite leurs états à travers un backend développé avec Flask, stocke les données dans une base de données SQLite et met à disposition un tableau de bord web permettant à l'utilisateur d'interagir avec les différents équipements.

## 2. Fonctionnalités principales

- Simulation d'objets connectés.
- Surveillance et contrôle des équipements en temps réel.
- Communication MQTT à l'aide de messages au format JSON.
- Gestion des modes HOME et AWAY.
- Automatisation de l'éclairage basée sur la détection de mouvement.
- Alertes de sécurité en cas d'ouverture de la porte lorsque le mode AWAY est activé.
- Contrôle du chauffage et de la climatisation.
- Modes de gestion climatique automatique et manuel.
- Historique des événements et des commandes.
- Stockage persistant des données avec SQLite.
- Déploiement des services à l'aide de Docker Compose.

## 3. Technologies utilisées

| Composant | Technologie |
|---|---|
| Backend | Python, Flask |
| Frontend | HTML, CSS, JavaScript |
| Communication | MQTT |
| Broker MQTT | Eclipse Mosquitto |
| Surveillance des flux | Node-RED |
| Base de données | SQLite |
| Serveur Web | Nginx |
| Conteneurisation | Docker, Docker Compose |

## 4. Architecture du système

Le projet repose sur quatre services principaux :

1. **Mosquitto :** broker MQTT chargé de gérer les échanges de messages entre les différents composants du système.
2. **Node-RED :** outil utilisé pour surveiller les flux MQTT et visualiser les messages échangés.
3. **Backend :** application Flask responsable de la gestion des équipements, des automatisations, des points d'accès API et des opérations sur la base de données.
4. **Frontend :** tableau de bord web permettant à l'utilisateur de surveiller et de contrôler les équipements. Il est servi par Nginx.

Le backend prend en charge l'automatisation de l'éclairage liée à la détection de mouvement ainsi que la logique de sécurité des modes HOME et AWAY. Node-RED est utilisé pour surveiller les messages MQTT.

## 5. Structure du projet

```text
smart-home-dashboard/
├── backend/
│   ├── devices/
│   ├── app.py
│   ├── climate.py
│   ├── database.py
│   ├── mqtt_client.py
│   ├── main.py
│   ├── Dockerfile
│   └── requirements.txt
├── database/
├── docs/
├── frontend/
│   ├── images/
│   ├── index.html
│   ├── appareils.html
│   ├── securite.html
│   ├── journal.html
│   ├── script.js
│   └── style.css
├── mosquitto/
├── node-red/
├── docker-compose.yml
├── requirements.txt
└── README.md
```

## 6. Installation et exécution

### Prérequis

- Docker
- Docker Compose
- Git

### Configuration

Créer un fichier `.env` à la racine du projet afin de définir les identifiants MQTT nécessaires au backend et à la configuration du broker.

**Important :** ce fichier contient des informations sensibles. Il ne doit pas être publié ni ajouté au dépôt GitHub.

### Lancement du projet

Ouvrir un terminal dans le répertoire du projet et exécuter la commande suivante :

```bash
docker compose up --build -d
```

### Accès aux services

| Service | Adresse |
|---|---|
| Tableau de bord | http://localhost:8000 |
| API Backend | http://localhost:5000 |
| Node-RED | http://localhost:1880 |
| Broker MQTT | localhost:1883 |

### Arrêt du projet

Pour arrêter les services, exécuter :

```bash
docker compose down
```

## 7. Automatisation des équipements

### Détection de mouvement

Lorsque le système fonctionne en mode HOME :

- Mouvement détecté → La lampe s'allume (ON).
- Absence de mouvement → La lampe s'éteint (OFF).

### Modes HOME et AWAY

- **HOME :** fonctionnement normal de la maison avec activation automatique de l'éclairage selon la détection de mouvement.
- **AWAY :** la lampe est automatiquement éteinte et le système surveille l'activité de la porte.

### Alerte de sécurité

Lorsque le mode AWAY est activé et que la porte s'ouvre, une alerte de sécurité est enregistrée dans l'historique des événements.

### Gestion du climat

Le système comprend les équipements et modes suivants :

- Chauffage.
- Climatisation.
- Capteur de température.
- Mode AUTO.
- Mode MANUAL.

En mode AUTO, le chauffage et la climatisation sont contrôlés automatiquement selon les seuils de température configurés.

En mode MANUAL, l'utilisateur peut contrôler directement le chauffage et la climatisation depuis le tableau de bord.

## 8. Communication MQTT

Le système utilise le protocole MQTT pour échanger des messages entre les différents composants.

Exemples de topics utilisés :

```text
home/motion/state
home/lamp/command
home/#
```

Les messages sont échangés au format JSON et contiennent les champs suivants :

- `device_id` : identifiant de l'équipement.
- `timestamp` : date et heure du message.
- `values` : valeurs ou état de l'équipement.

Exemple de message JSON :

```json
{
  "device_id": "lamp",
  "timestamp": "2026-12-16T12:00:00",
  "values": {
    "state": "ON"
  }
}
```

## 9. API Backend

Le backend met à disposition plusieurs points d'accès API permettant de consulter les états des équipements et de contrôler le système.

| Méthode | Endpoint | Description |
|---|---|---|
| GET | `/api/devices` | Récupérer les états des équipements |
| POST | `/api/devices/<device>` | Envoyer une commande à un équipement |
| GET | `/api/mode` | Récupérer le mode de fonctionnement de la maison |
| POST | `/api/mode` | Modifier le mode de fonctionnement |
| GET | `/api/events` | Consulter l'historique des événements |
| GET | `/api/climate` | Récupérer les informations climatiques |
| POST | `/api/climate/mode` | Modifier le mode de gestion climatique |

## 10. Base de données et persistance

Le projet utilise SQLite pour stocker les informations suivantes :

- Les états des équipements.
- Les commandes envoyées.
- Les événements enregistrés.

Le répertoire de la base de données est monté dans Docker afin de conserver les données même après le redémarrage du conteneur Backend.

## 11. Tests et validation

Les scénarios suivants ont été testés :

- La détection d'un mouvement allume automatiquement la lampe en mode HOME.
- L'absence de mouvement éteint automatiquement la lampe.
- Le chauffage et la climatisation peuvent être contrôlés depuis le tableau de bord.
- L'ouverture de la porte en mode AWAY déclenche une alerte de sécurité.
- Les états des équipements sont correctement affichés sur le tableau de bord.
- Les événements sont affichés dans la page Journal.
- Les échanges MQTT sont surveillés à l'aide de Node-RED.
- La persistance des données SQLite est vérifiée après le redémarrage du conteneur Backend.

## 12. Développeuses

## 12. Développeuses

- Soukayna Adrissi — [@adrissi658-tech](https://github.com/adrissi658-tech)
- Fatima Ez-zahra Bimouhen — [@fatimaezahra-bimouhen](https://github.com/fatimaezahra-bimouhen)

## 13. État d'avancement du projet

Les fonctionnalités principales du système ont été implémentées et testées. La documentation et la préparation des livrables finaux sont en cours.