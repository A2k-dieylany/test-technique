# Partie C — Réflexion système

## 1. Diagnostic en production : "J'ai payé mais je n'ai pas accès au cours"

Voici ma démarche de diagnostic, étape par étape :

1. **Vérification du côté client / agrégateur :**
   - Demander le numéro de transaction (ou téléphone) au client.
   - Vérifier sur le dashboard de l'agrégateur (Wave/Orange Money) si la transaction est bien marquée en `SUCCESS`.

2. **Vérification de la réception du webhook :**
   - Chercher dans les logs (Datadog/Sentry) avec le `transaction_id`.
   - Si aucun log de réception : le problème vient de l'agrégateur qui n'a pas envoyé le webhook (ou un problème réseau/pare-feu). Solution : déclencher un replay manuel depuis l'agrégateur.

3. **Vérification en base de données (`PaymentEvent` et `Order`) :**
   - Si le webhook a été reçu : vérifier la table `PaymentEvent` pour ce `transaction_id`.
   - **Cas A : Statut 403 / 400** : Le webhook a été rejeté (signature invalide ou payload malformé). Vérifier les clés secrètes.
   - **Cas B : Statut 422 (Incohérence)** : Le montant reçu diffère du montant de la commande (`anomaly` est rempli). La commande ne peut pas être validée automatiquement.
   - **Cas C : `PaymentEvent.processed = True` mais `Order.status != 'paid'`** : Problème dans la transaction atomique (rare).
   - **Cas D : `Order.status = 'paid'`** : Le problème est dans le processus de **livraison**. 

4. **Vérification de la livraison :**
   - Analyser les logs du `trigger_delivery()` ou de la file Celery.
   - Si l'API d'accès au cours (ex: CMS Payload) a échoué, rejouer la tâche de livraison spécifiquement pour cette commande.

---

## 2. Performance : 3 leviers pour une page Next.js en 3G au Sénégal

Pour garantir une page produit ultra-rapide sur mobile en 3G :

1. **Rendu Statique (SSG/ISR) :**
   - Les données du cours ne changent pas à chaque seconde. Générer la page au build (`getStaticProps`) ou via ISR (revalidation). Le serveur renvoie du HTML pur, le First Contentful Paint (FCP) est immédiat, sans attendre l'exécution de JavaScript côté client.
   
2. **Optimisation drastique des images (Next/Image) :**
   - Servir des formats modernes (WebP/AVIF), retaillés exactement pour la largeur des écrans mobiles (srcset).
   - Activer le Lazy Loading pour les images hors de la ligne de flottaison (ex: témoignages bas de page). L'image hero *doit* avoir `priority=true` pour le LCP.

3. **Bundle splitting et limitation stricte du JavaScript :**
   - En 3G, télécharger et *parser* le JS coûte cher au CPU mobile.
   - Utiliser des composants React Server Components (App Router) par défaut pour ne pas envoyer leur code JS au client. 
   - Retarder le chargement des scripts non critiques (ex: Chatbot, Analytics) avec `next/script` et `strategy="lazyOnload"`.

---

## 3. Qualité : Stratégie de tests (2 devs, pas de QA)

Dans un contexte de petite équipe très lean (startup), l'objectif est le ROI maximum pour l'effort de test. Le curseur ne doit pas être à 100% de couverture.

**Où placer le curseur :**
- **100% de couverture sur la logique métier critique (Backend) :** Les flux de paiement (idempotence, cohérence) et les règles d'anti-doublons. Ce sont les zones où un bug coûte directement de l'argent ou de la crédibilité. Tests unitaires (rapides, fiables).
- **Tests d'intégration sur les APIs principales :** Vérifier que `POST /webhooks/payment` et `POST /registrations` répondent les bons codes HTTP.
- **Frontend : Tests E2E minimaux sur les chemins critiques (Happy paths) :** Playwright/Cypress juste pour vérifier que l'utilisateur peut cliquer sur "Acheter" et remplir le formulaire. 
- **Zapper les tests unitaires frontend (UI) :** Les composants UI changent trop vite en startup. S'appuyer sur TypeScript pour rattraper les erreurs de props, plutôt que de maintenir des tests UI fragiles.
- **Code Review obligatoire :** Même à 2 devs, la revue de code est le filet de sécurité le plus asymétrique (haut ROI, faible effort) pour intercepter les failles logiques (ex: race conditions).

---

## 4. Dette : Raccourci technique acceptable

**Exemple de raccourci acceptable (Startup Phase) :**
Utiliser le **système de fichiers ou une simple base SQL (ex: SQLite) comme queue de messages** rudimentaire ou exécuter les webhooks sortants de manière **synchrone** (comme fait dans la Partie B2 pour simplifier). Cela évite de devoir déployer et maintenir Redis + Celery + RabbitMQ quand on a peu de trafic.

**Le signal qu'il faut rembourser :**
- L'API commence à faire des timeouts (504) car les appels synchrones bloquent les workers HTTP (ex: Gunicorn).
- L'agrégateur de paiement met 5 secondes à répondre, bloquant l'UI utilisateur.
- Le volume dépasse les dizaines de requêtes par seconde, et on perd des webhooks.
À ce moment, il devient justifié d'investir du temps pour introduire Celery/Redis et passer le traitement en asynchrone robuste.
