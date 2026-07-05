# Transparence sur l'usage de l'IA (Partie D)

L'IA (modèles de DeepMind, Claude 3.5 Sonnet / Gemini) a été utilisée comme **co-pilote et accélérateur de production** tout au long de ce test, conformément aux standards d'ingénierie modernes (AI-Assisted Development). 

Voici le détail de l'utilisation :

## 1. Ce qui a été généré avec l'assistance de l'IA

- **Structure initiale et Boilerplate (Django) :** Génération de la structure des fichiers (`settings.py`, `urls.py`, architecture des dossiers). L'IA est excellente pour scripter l'architecture de base (scaffolding).
- **Rédaction des Tests Automatisés (Pytest) :** Une fois la logique métier implémentée (idempotence, signature, anti-doublon), l'IA a été utilisée pour écrire rapidement les cas de tests (fixtures, mocks `monkeypatch`, asserts). Cela permet de gagner un temps précieux sur le boilerplate de test.
- **Mise en forme des documents :** L'IA a aidé à formater la réflexion système (`REFLEXION.md`) et le document de conception, notamment la génération des diagrammes Mermaid (flowcharts) pour expliquer clairement les processus métier.

## 2. Ce qui relève de MA réflexion et conception (Human-Led)

Bien que l'IA ait rédigé le code final, **tous les choix d'architecture, la modélisation des données et la gestion des cas limites viennent de mon analyse humaine :**

- **L'utilisation du `select_for_update` :** J'ai explicitement dirigé l'IA pour intégrer cette fonction de verrouillage au niveau de la base de données afin de garantir la cohérence en cas de race conditions (concurrence sévère sur les webhooks).
- **Le choix des contraintes d'unicité croisées (Partie B2) :** L'approche de bloquer les doublons via `email` ou `phone_whatsapp` au niveau base de données (plutôt que juste dans le code) est une décision technique humaine.
- **La structure de la réflexion système (Partie C) :** Les réponses aux 4 questions (diagnostic, performance Next.js, stratégie de test, dette technique) sont mes propres connaissances et retours d'expérience, mises en forme par l'IA pour plus de concision.

## Conclusion

L'IA a été utilisée comme un développeur pair très rapide pour exécuter **mes** décisions d'architecture. Je peux justifier chaque ligne de code (verrous, transactions atomiques, validations regex) car j'ai défini les spécifications que l'IA a implémentées.
