# Changelog

## 1.6.1
- **Unités** (relecture HACS, [hacs/default#16765](https://github.com/hacs/default/pull/16765)) : °C à l'intérieur, conversion aux bords avec `TemperatureConverter` : consignes (y compris la consigne d'arrêt `off_temp`) converties vers `hass.config.units.temperature_unit` juste avant `climate.set_temperature`, comparées à la consigne actuelle dans la même unité, bornées à `min_temp` / `max_temp` et arrondies au pas de l'appareil dans cette unité ; `current_temperature` des appareils et sonde (selon son `unit_of_measurement`) ramenés en °C (correction d'après la sonde, température de la pièce) ; graphique de la journée de la carte en °C sur une installation en °F.
- **Suppression d'une pièce** : l'appareil de la pièce est retiré du registre des appareils.
- Tests : installation en °F (`tests/test_units.py`).

## 1.6.0
- **Journées types pilotées par une entité** ([#5](https://github.com/kaaribou/climat-holm/issues/5)) : en plus du planning par jours de la semaine, une pièce peut suivre un **planning par journées types** (Travail, Veille de repos, Repos…), créées et nommées dans les réglages généraux. La journée du jour est choisie par une **entité de Home Assistant** (ex. `sensor.profil_journee`) : table « état → journée type » et journée par défaut si l'entité est indisponible. Changement pris en compte tout de suite. Une journée type ne dépend pas de la veille : avant son premier créneau, la pièce est à l'arrêt (sauf créneau à 00:00).
- **Contexte propre à une pièce** : une pièce peut remplacer l'entité de la maison par la sienne, avec sa propre table (mode Invité pour la chambre d'amis, présence pour le garage…).
- **Plannings séparés chauffage / clim** (option de pièce) : deux jeux de plannings conservés, celui de la saison s'applique ; au départ, les plannings clim sont une copie du chauffage. Valable pour les deux types de planning.
- **Saison suivant une entité** : la saison peut être synchronisée sur une entité externe (ex. le mode d'une centrale commune), avec une table d'états (`heat` / `cool` reconnus tels quels). Le sélecteur de saison de la carte est alors grisé.
- **Arrêt par consigne** (option de pièce `off_temp`) : à l'arrêt, l'appareil garde son mode et reçoit cette consigne (ex. 0 °C), pour les installations à centrale commune.
- Carte : journée type du jour sur chaque tuile et dans la pièce, liste des journées types avec « aujourd'hui », choix de la saison affichée (chauffage / clim) pour consulter et modifier sans activer, éditeur de journée avec copie vers les autres journées types et d'autres pièces. Gestion des journées types (créer, renommer, supprimer) dans les réglages généraux.
- Thermostat de pièce `climate.holm_<pièce>` : nouveaux attributs `season` et `daytype`.
- Nouvelles commandes WebSocket `climat_holm/daytype` et `climat_holm/daytype_schedule` ; `climat_holm/schedule` accepte `season`.
- Tests automatiques des journées types, des plannings par saison, de la saison synchronisée et de l'arrêt par consigne. Traductions dans les 8 langues. Sans ces réglages, rien ne change. Redémarrage de Home Assistant nécessaire.

## 1.5.0
- **Découper la carte** ([#4](https://github.com/kaaribou/climat-holm/issues/4)) : nouvelle option de carte `show` (« Parties affichées » : `header`, `rooms`, `chart`, `add`), combinable avec `rooms` pour faire une carte d'en-tête et une carte par pièce. Par défaut tout est affiché, comme avant.
- Une carte qui n'affiche qu'une pièce : la tuile devient la carte, demi-largeur par défaut dans les vues en sections.
- Le détail d'une pièce s'adapte à la largeur de la carte (mise en page étroite dans une petite carte, et plus seulement sur un petit écran).
- Traductions de la nouvelle option dans les 8 langues.

## 1.4.0
- **Préréglages Confort, Éco, Hors-gel et Absent** (#3) sur chaque pièce et sur son thermostat `climate.holm_<pièce>`, utilisables même quand l'appareil n'a pas de préréglage. Températures dans les réglages (chauffage : Confort, Éco, Hors-gel ; clim : Confort, Éco ; hors-gel et absence arrêtent la clim). Le préréglage remplace le planning jusqu'à ce qu'on l'annule. Nouvelle action `climat_holm.set_preset` (une pièce, plusieurs, ou toutes).
- **Correction d'après la sonde : sécurité de sens** (#3). Tant que la pièce n'a pas atteint sa consigne, la consigne envoyée n'est plus baissée en chauffage ni montée en clim : une clim murale qui lit trop bas au démarrage chauffe à pleine puissance.
- README : où trouver l'import Climate Scheduler après l'installation.
- Tests automatiques des préréglages et de la correction.

## 1.3.0
- **Consigne ajustée d'après la sonde** ([#2](https://github.com/kaaribou/climat-holm/issues/2)) : nouvelle option de pièce `sensor_regulate` (« Ajuster la consigne des appareils d'après la sonde »). Consigne envoyée = consigne + (température de l'appareil − température de la sonde), bornée à ±3 °C, arrondie au pas de l'appareil, changée au plus toutes les 10 minutes et seulement si elle varie d'au moins un pas. Inactive en mode Manuel, à l'arrêt, et si la sonde ou l'appareil n'a pas de température (consigne normale). Correction affichée sur la tuile et dans la pièce (attribut `sensor_adjust` de l'état de la pièce). Sans l'option, rien ne change.
- **Programmation du jour** : graphique sous les pièces, consigne programmée de chaque pièce de 0 h à 24 h (profil actif), heure actuelle, bulle au survol, légende cliquable (clic : masquer / afficher, double-clic : seulement cette pièce), température réelle du jour en option. Replié par défaut ; options de carte `day_chart` (`collapsed`, `open`, `hide`) et `day_chart_real`. Choix mémorisés par le navigateur.

## 1.2.0
- **8 langues** : traductions allemand, espagnol, italien, néerlandais, portugais et polonais ajoutées (configuration, options, entités, actions), en plus du français et de l'anglais. Carte HOLM Climat traduite elle aussi (éditeur compris), avec une nouvelle option `language` ; elle suit sinon la langue du profil Home Assistant (anglais si la langue n'est pas traduite).
- README en anglais (`README.en.md`).

## 1.1.1
- **Mise à jour de la carte toujours prise en compte** : l'adresse de la ressource Lovelace utilisait un numéro de version resté à 1.0.0, donc un navigateur pouvait continuer d'afficher l'ancienne carte depuis son cache après une mise à jour. Elle contient maintenant la version de l'intégration et une empreinte du fichier de la carte : toute nouvelle version change l'adresse et force le rechargement.

## 1.1.0
Éditeur de journée plus précis ([#1](https://github.com/kaaribou/climat-holm/issues/1)).

- **Réglage de la fin** d'une plage (− / +), à côté du début. Sur la dernière plage de la journée, « − » ajoute un arrêt avant minuit.
- **Glissement fluide** des poignées au pas de 5 minutes (le suivi ne se perd plus pendant le glissement) ; les boutons − / + restent calés sur le quart d'heure.
- **Options visibles dans la frise** : chaque plage affiche mode, consigne et options (« Ventil. · Vitesse 1 · Balayage »), avec le texte complet au survol.
- **Petits créneaux accessibles** : flèches ‹ › « Créneau 2 / 5 » dans le panneau, flèches ← → du clavier, bouton « Parcourir les créneaux », et un toucher sur une poignée sélectionne son créneau. Poignées plus fines pour laisser la place aux plages courtes.

## 1.0.0
Première version.

- **Programmation pièce par pièce** : un planning par jour et par pièce, plusieurs appareils par pièce, sonde de température facultative.
- **Carte Lovelace fournie** (enregistrée automatiquement) : vue d'ensemble, pièce, éditeur de journée à poignées, réglages ; thème automatique clair / sombre.
- **Chauffage et clim** : saison Chauffage / Clim, et mode par créneau (chauffe, clim, chaud/froid, déshumidification, ventilation seule).
- **Options des appareils** par pièce, par créneau et en mode manuel : préréglage, ventilation, oscillation verticale et horizontale.
- **Actions rapides** : boost, créneau suivant, consigne temporaire, Auto / Manuel / Arrêt, absence, tout arrêter.
- **Profils** (création, renommage, suppression), copie de journées et de semaines entre pièces.
- **Fenêtres** : arrêt après un délai réglable.
- Entités : un thermostat par pièce, interrupteurs Programmation / Absence / Tout arrêter, listes Profil et Saison ; actions `boost`, `next_slot`, `cancel_override`, `set_profile`, `set_away`.
- Import des plannings de Climate Scheduler.
