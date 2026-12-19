
# Architecture du système Novara Smart Home Hub

## 1. Présentation générale

Novara Smart Home Hub est une solution de maison intelligente basée sur l'Internet des Objets (IoT). Elle permet de superviser et de contrôler plusieurs équipements domestiques à travers une interface Web.

Le système repose sur une architecture composée d'une application Web, d'un backend local, d'une base de données SQLite et d'une infrastructure de communication MQTT.

## 2. Architecture globale

```mermaid
flowchart TB
    U["Utilisateur"]
    UI["Frontend Web<br/>HTML - CSS - JavaScript"]
    API["Backend Flask<br/>API REST"]
    SIM["Simulation des équipements<br/>Lampe - Chauffage - Climatisation<br/>Température - Porte"]
    AUTO["Moteur d'automatisation<br/>HOME / AWAY<br/>Climate Control"]
    DB[("SQLite<br/>États - Commandes - Événements")]
    MQTT["Client MQTT<br/>Paho MQTT"]
    BROKER["Mosquitto<br/>Broker MQTT"]
    NR["Node-RED<br/>Surveillance des messages"]

    U --> UI
    UI <-->|"HTTP / REST"| API
    API <--> SIM
    API --> AUTO
    AUTO <--> SIM
    API <--> DB
    API <--> MQTT
    MQTT <-->|"Messages JSON"| BROKER
    BROKER -->|"Messages MQTT"| NR
```


## 3. Description des composants

### 3.1 Frontend Web

Le frontend constitue l'interface utilisateur du système. Il permet de consulter l'état des équipements, de changer le mode de fonctionnement et de visualiser les événements enregistrés.

Technologies utilisées :
- HTML
- CSS
- JavaScript

### 3.2 Backend

Le backend est développé avec Flask en Python. Il assure la gestion des requêtes HTTP, des équipements, des automatisations et de la communication avec les autres composants.

### 3.3 Communication MQTT

Le protocole MQTT assure l'échange de messages entre le backend, le broker Mosquitto et Node-RED.

Les messages utilisent le format JSON et contiennent notamment l'identifiant de l'équipement, un horodatage et les valeurs transmises.

### 3.4 Node-RED

Node-RED permet de visualiser et de surveiller les messages MQTT échangés dans le système.

### 3.5 Base de données SQLite

SQLite assure la persistance des informations, notamment les états des équipements, les commandes et les événements.

## 4. Fonctionnement général

L'utilisateur interagit avec l'interface Web. Les actions sont transmises au backend à travers une API REST.

Le backend traite les requêtes, met à jour les états des équipements, applique les règles d'automatisation et enregistre les informations dans SQLite.

La communication MQTT permet ensuite l'échange de messages au format JSON. Node-RED permet de surveiller ces échanges.

## 5. Déploiement

Les différents services sont exécutés à l'aide de Docker Compose :
- Backend Flask
- Frontend Web
- Broker Mosquitto
- Node-RED

Cette organisation facilite le lancement et la gestion de l'environnement local.
