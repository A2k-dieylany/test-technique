# Conception et Choix d'Architecture

Ce document détaille l'approche conceptuelle derrière l'implémentation des deux API (Partie A et Partie B2).

## Partie A : Webhook de Paiement Fiable

L'enjeu principal est de garantir qu'une commande n'est payée et livrée **qu'une seule fois**, même si l'agrégateur (Wave, Orange Money via Bictorys) subit un bug et rejoue le webhook 10 fois de suite, tout en étant robuste aux tentatives de fraude (modification du montant).

### Flow d'Idempotence et Sécurité

1. **Sécurité Edge (Vérification Signature) :**
   Avant même de parser complètement le JSON ou de toucher la DB, on vérifie la signature HMAC-SHA256 du body brut de la requête. Si ça ne matche pas le secret, on rejette (403). Cela protège contre les attaques de rejeu par des acteurs malveillants.

2. **Idempotence Base de données :**
   La table `PaymentEvent` a une contrainte `unique=True` sur le champ `transaction_id`. Si un webhook arrive, on vérifie s'il existe. Si oui -> on retourne 200 OK immédiatement pour dire à l'agrégateur "C'est bon, on l'a déjà".

3. **Verrouillage et Transaction Atomique :**
   ```python
   with transaction.atomic():
       order = Order.objects.select_for_update().get(id=order_id)
   ```
   Ce bout de code est le cœur du système. Il ouvre une transaction et **verrouille la ligne de la commande** (PostgreSQL). Si deux webhooks pour la même commande arrivent exactement à la même milliseconde, la base de données mettra le deuxième en file d'attente. Cela évite d'évaluer deux fois `if order.status != 'paid'` comme `True`.

4. **Cohérence Financière :**
   On compare strictement `order.amount` et `payload['amount']`. Si un client modifie le payload pour payer 100 FCFA au lieu de 15000 FCFA (et parvient miraculeusement à forger une signature), le système l'intercepte, enregistre l'événement avec `processed=False` et `anomaly="Montant incohérent"`, et refuse de valider la commande (422).

## Partie B2 : API d'Inscription Anti-Doublons

Le contexte est un lancement de pub : fort trafic, utilisateurs parfois maladroits (cliquent deux fois), risque de bots.

### Stratégie Anti-Doublons

La spécification dit : "Même personne qui s'inscrit 2 fois (même email OU même téléphone) -> une seule inscription".

L'erreur classique est de faire deux requêtes :
`if exists(email) or exists(phone): raise Error`
Cela est vulnérable aux "race conditions".

**Ma solution :**
1. J'ai mis des contraintes `unique=True` sur le modèle `Registration` pour `email` ET pour `phone_whatsapp`.
2. Au niveau de la vue (View), je fais une vérification préliminaire avec un `OR` (Q objects).
3. Si la vérification passe mais qu'une race condition a lieu (deux requêtes exactes insérées à la milliseconde près), la base de données lèvera une `IntegrityError` que j'attrape (try/except) pour renvoyer proprement l'erreur 409 Conflict. C'est la garantie absolue de ne pas avoir de doublon.

### Format Téléphone International

J'utilise une expression régulière stricte : `^\+221[0-9]{9}$`.
Pourquoi ? En Afrique de l'Ouest, les formats de numéros sont cruciaux pour les SMS et WhatsApp. Ne pas standardiser dès l'entrée pollue la base de données et fait échouer les campagnes d'automatisation CRM par la suite.
