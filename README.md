# Xarala — Test Technique Full-Stack

## Installation rapide

**Prérequis** : Python 3.11+ (Recommandé)

1. **Créer et activer un environnement virtuel :**
   ```bash
   python -m venv venv
   source venv/bin/activate  # Sur Windows : .\venv\Scripts\activate
   ```

2. **Installer les dépendances :**
   ```bash
   pip install django djangorestframework requests pytest pytest-django
   # Ou pip install -r requirements.txt si présent
   ```

3. **Migrations et lancement (Base de données SQLite locale) :**
   ```bash
   python manage.py makemigrations payments registrations
   python manage.py migrate
   python manage.py runserver
   ```

## Lancer les tests

```bash
python -m pytest -v
# ou
python manage.py test
```

## Structure du projet

Ce projet implémente :
- **Partie A (App `payments`)** : Un endpoint de webhook de paiement `/webhooks/payment/` ultra-sécurisé avec vérification HMAC-SHA256, idempotence garantie et vérification de cohérence du montant.
- **Partie B2 (App `registrations`)** : Une API d'inscription anti-doublons `/registrations/` avec rate limiting, validation stricte de numéro (+221) et déclenchement d'un webhook sortant asynchrone (simulé).
- **Partie C et conception** : Voir les fichiers `REFLEXION.md` et `CONCEPTION.md`.

## Choix Techniques et Arbitrages

### 1. Base de données : SQLite vs PostgreSQL
J'ai utilisé **SQLite** par défaut pour faciliter l'évaluation (zero-setup). 
Cependant, dans le code `payments/views.py`, j'utilise `select_for_update()` dans une transaction atomique. **Attention :** SQLite ne supporte pas complètement le verrouillage de ligne (row-level lock). En production, **PostgreSQL est absolument obligatoire** pour garantir que deux webhooks concurrents pour la même transaction ne soient pas traités simultanément.

### 2. Rate Limiting (Partie B2)
J'ai utilisé le `AnonRateThrottle` natif de Django REST Framework configuré à 10 requêtes / minute. C'est un compromis léger. En production réelle sous fort trafic (lancement de pub), j'ajouterais Redis pour gérer le throttling distribué.

### 3. Webhook Sortant Synchrone
Le webhook sortant dans `registrations/services.py` est appelé de manière **synchrone** avec la librairie `requests` et un `urllib3.util.retry.Retry`. 
**Arbitrage :** C'est acceptable pour un prototype, mais en production, cela ralentit le temps de réponse de l'API d'inscription. Il faudrait pousser cette tâche dans une file d'attente (Celery + RabbitMQ/Redis).

## Ce que je ferais avec plus de temps

1. **Dockerisation :** Ajouter un `docker-compose.yml` incluant PostgreSQL, Redis, et un worker Celery.
2. **Swagger/Redoc :** Intégrer `drf-spectacular` pour générer une documentation OpenAPI automatique.
3. **Tests End-to-End :** Mettre en place des tests d'intégration complets avec une vraie base de données de test PostgreSQL pour valider le comportement exact des locks.
4. **Honeypot/ReCAPTCHA v3 :** Sur l'endpoint d'inscription pour mieux filtrer les bots sans pénaliser l'UX.
