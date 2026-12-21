# Démiurge · Protocole de développement 0.1

[Accueil](README.md) · [Spécification complète (PDF)](docs/MicroDuck-Specification.pdf) · [Physical-JEPA](https://github.com/CLMNTGQ/Physical-JEPA) · [Probe-or-Step](https://github.com/CLMNTGQ/probe-or-step)

21 décembre 2026. Démiurge définit une convention de simulation commune aux deux études, qui conservent leurs dépôts indépendants. Ce banc vérifie une dalle isolée sur glissière. Il ne contient ni le robot, ni ses poids, ni une campagne d’apprentissage. La réponse de la dalle aux pas de MicroDuck reste à mesurer. Les critères et résultats historiques restent inchangés.

## Rejouer les contrôles numériques

Environnement utilisé sous Linux x86-64, Python 3.12.16. Exécuter depuis la racine du dépôt.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python check.py
python bench.py --out replay
python bench.py --flush --out replay-flush
```

Le test reconstruit deux séries de 54 cas chacune dans un répertoire temporaire, compare les résultats aux CSV archivés, vérifie les limites analytiques de la relaxation, la réponse sans charge et l’invariance des franchissements de seuil entre 2,5 et 1,25 ms. Le mode --flush reproduit la première version de la glissière, dont la limite de remontée était nulle. L’option par défaut donne 2 mm de marge au rebond afin de ne pas confondre cette limite avec le ressort de renfort. Le guide est un choix de développement pris après la vérification initiale. Conserver les deux résultats.

- [Paramètres et contrats](environment.yaml). Seuls les champs de la dalle, de la simulation et du contrôle isolé pilotent le banc numérique. Les sections concernant les deux études décrivent des contrats proposés.
- [Modèle MuJoCo de la plaque](bench.py). La loi de Maxwell a un état r en mètres en dehors de mjData. Le modèle additionne le ressort de base, un amortisseur, une branche de Maxwell et un renfort élastique unilatéral. Le poids du plateau est compensé. La glissière a des limites souples.
- [Table avec rebond](results/plate.csv) et [version initiale](results/flush/plate.csv). La colonne above_gap_ms compte les instants de fin de sous-pas strictement au-dessus du jeu pendant le chargement, multipliés par la durée du sous-pas. La colonne min_mm quantifie le rebond de signe négatif. peak_overshoot_mm concerne exclusivement le dépassement de la course maximale positive de 20 mm. Les temps z_200ms à z_1600ms sont relatifs au début de la force.
- [Tests](check.py). Les deux préparations au verrou sont des calculs analytiques. La simulation du mécanisme de verrouillage et ses éventuelles impulsions parasites ne sont pas validées ici.

Le banc reçoit une force prescrite F = (0,820658 kg + lest) × 9,81 m/s² pendant 600 ms, puis zéro pendant une seconde. Cette entrée sert au dimensionnement. **Retirer impérativement cette force prescrite lors de l’intégration du robot.** Les contacts MuJoCo transmettent sa charge réelle. Ne pas imposer de trajectoire de pied ni de loi temporelle de sol dépendante du scénario.

## Définition des mondes et de l’état

- z est la descente du plateau et r la déformation lente. La variable r ne représente ni l’identité du sol ni sa position. Le modèle utilise τ dr/dt = z − r. Pour un pas h, la mise à jour est r ← r + (1 − exp(−h/τ)) × ((z_avant + z_après)/2 − r). Le ressort de renfort ajoute une force opposée k₂ × max(0,z−g).
- Un épisode ordinaire démarre avec z, vitesse et r nuls. Ne rien réinitialiser entre deux contacts ni à la bifurcation. Les répétitions ne partagent pas des traces d’un épisode précédent. Le test d’histoires jumelles est une intervention séparée, à τ identique, faite avant l’approche.
- Les dalles rapides et lentes ont les mêmes masses, limites, frottements, aspect, raideurs élastiques initiale et relaxée. Seule τ les distingue au sein de chaque paire. Le support est une plateforme guidée à réponse globale. Il ne représente ni un sol déformable spatialement, ni un matériau réel étalonné.
- Lors d’une comparaison au moyen des histoires jumelles, à partir de r = 0, imposer 5 mm de déplacement pendant 0,4 s puis maintenir z = 0 pendant w. On obtient r(0) = 0,005 × (1 − exp(−0,4/τ)) × exp(−w/τ). À τ = 0,8 s et w = 0,1 ou 1 s, le départ est au même z, à la même vitesse et aux mêmes paramètres. Le corps est préparé séparément. Relâcher sans impulsion supplémentaire. Vérifier la vitesse et la pose juste après déclenchement, ainsi que l’état interne à l’arrivée sur la plaque.
- Le journal de préparation visible doit se limiter aux commandes externes et à leurs horodatages. Dans la version masquée, fournir exactement le même historique public aux deux mondes. Le code du scénario, la graine et le temps absolu ne doivent pas les distinguer. Ne pas pénaliser une prédiction probabiliste honnête lorsque le passé caché est indéterminable. Comparer à une règle temporelle et à l’intégration analytique de r. Avec une préparation parfaitement connue, le simple modèle peut suffire.

## Intégration MicroDuck proposée

1. Cloner le modèle de contact existant avec sa version épinglée de velstand et de BAM. Préserver la zone de départ rigide. Ajouter le corps mobile guidé après la définition du robot. Identifier les indices des articulations par nom, valider le nombre d’actionneurs et la masse du robot séparément de la masse totale. L’ancien test de masse globale doit porter sur le sous-arbre du robot. Le nouveau degré de liberté ne doit entrer ni dans les commandes ni dans l’observation publique.
2. Préparer l’état du robot sur le sol rigide. Après stabilisation, placer le bord de la dalle à 30 mm devant la limite avant des volumes de collision des pieds. Vérifier la continuité de la hauteur au repos, l’absence de chevauchement, l’absence de contact initial et le comportement de la tranche lors du rebond. Le choix de 30 mm et l’horizon de 2,4 s appartiennent au nouveau diagnostic. Rejouer L0 séparément et ajouter le témoin rigide à géométrie, fréquences et horizon identiques.
3. À 50 Hz, recevoir la vitesse souhaitée. Maintenir les mises à jour moteur à 200 Hz, les étapes de la glissière à 400 Hz par défaut et la lecture à 50 Hz. En subdivisant le pas physique, ne pas accélérer l’inférence, la file de délai ou le moteur. Comparer des relectures aux pas de 5, 2,5 et 1,25 ms. Séparer les erreurs de l’intégrateur du guide et les effets numériques du contact du pied.
4. Consigner côté évaluateur la pose du tronc, le premier appui et l’appui suivant par pied, les forces normales, le glissement, z, vitesse, r, l’engagement du renfort et la durée au-delà du jeu. Agréger les contacts multiples d’un même pied. Compter la fraction d’épisodes comportant un véritable second appui sur la surface, y compris les échecs au dénominateur. Un pivot du tronc ne garantit pas une mesure informative.
5. Le contrat commun peut exposer reset, snapshot, restore, advance et observe. La sauvegarde inclut les états MuJoCo nécessaires à la reprise, r, la phase des horloges, la file de commandes, l’état de BAM, la mémoire du contrôleur et les paramètres mutables du modèle. Régénérer les bruits avec des flux associés à la famille, à la répétition et au temps, jamais à l’ordre des branches. Inverser les mondes et l’ordre des branches pour détecter les fuites. Le code public ne peut appeler aucune méthode d’inspection réservée à l’évaluateur.

## Évaluation par étude

**Physical-JEPA.** À chaque appel, une seule bibliothèque de marches sur des couples sources. La masse et le jeu sont des indices d’évaluation, jamais transmis au modèle. Chaque bibliothèque réunit trois chemins dont chaque arête est parcourue depuis un état indépendant avec les commandes 5 et 2. Séparer les familles avant toute normalisation. Geler encodeurs et prédicteur avant le lecteur. Évaluer les huit commandes à partir de deux prévisions indépendantes et former les différences seulement après. Les essais de combinaisons manquantes excluent des paires sur tout l’apprentissage, y compris les deux temps de relaxation. La comparaison Γ exige un ajustement commun qui laisse les deux paires hors apprentissage. Regrouper l’incertitude par famille et publier chaque initialisation.

Le contrôle mécanique reçoit la même proprioception. Une possibilité consiste à identifier masse, amortissement et loi de support dans la famille de modèles connue, par minimisation de la distance simulée aux traces sources, puis à dérouler les huit commandes. Intégrer le même a priori sur les variables de départ inconnues. Documenter les budgets d’identification et le fait que connaître la famille de lois est un avantage structurel. Le modèle à paramètres exacts est un oracle distinct. Comparer les erreurs de trajectoire, l’amplitude, l’effet signé et sa dépendance à la charge. Ne pas confondre le contraste de charge avec un simple effet de matériau.

**Probe-or-Step.** Les deux bibliothèques candidates sont connues, le tirage de la dalle installée est caché. La décision est prise avant t = 0. Pour les deux gestes, le même découpage de temps est appliqué. Le paquet est la suite des 50 échantillons de 20 voies enregistrés pendant la première seconde avec la commande, sans les mesures de la suite. Les contrôleurs masqués gardent le contrôle réflexe ordinaire mais n’obtiennent pas ce paquet pour choisir la suite. Les trajectoires peuvent être rejouées hors ligne sous les différents masques. La première évaluation se fait sans dépendance au JEPA. Un passage ultérieur de prévisions ne sera informatif que si le modèle prédit aussi les réponses aux séquences correspondantes.

Le préfixe B et les lecteurs sont ajustés sur les familles d’apprentissage. La calibration s’effectue séparément. Estimer les scores sur familles distinctes. Les intervalles de calibration proposés reprennent les bornes −10, −5, 0, 5 et 10 points. Conserver les intervalles vides. Rapporter le comparateur direct D, le meilleur préfixe sans coût B, la meilleure commande constante et la règle ignorant le régime physique. Le seuil du sélecteur est strictement supérieur à zéro. Un point vaut 0,01 unité de succès. Le prix de la sonde est conventionnel. Aucune durée supplémentaire ne doit être imputée puisque les branches ont le même horizon.

Pour chaque départ et préfixe, Y(w,b) indique la réussite de la suite b dans le monde w. La valeur de connaître le monde, avec les deux tables d’issues déjà disponibles, est la moyenne des maxima par monde moins le maximum des moyennes par suite. Avec deux mondes équiprobables et un succès binaire, elle vaut 0,5 si leurs ensembles de suites réussies sont non vides et disjoints, zéro sinon. Cette valeur conditionnelle ne borne ni le bénéfice mécanique d’un autre mouvement ni ce qu’une lecture apprend sur le départ lui-même.

## Référence exploratoire sur les résultats antérieurs

```bash
python check_previous.py /chemin/vers/Physical-JEPA/sweep
```

Ce calcul facultatif demande le [dépôt de l’étude 01 à la révision indiquée](https://github.com/CLMNTGQ/Physical-JEPA/tree/f0beef4bfb9c77354e22e642ba87cbbb131c1405/sweep). Il ne lit que les banques et prévisions déjà publiées sur cette branche. L’ancien diagnostic porte sur la différence A moins B pour 32 familles, 12 réglages, trois masses et huit actions. Si d₁ et d₂ sont les deux répétitions et d̄ la moyenne sur les charges au sein d’une répétition, la part spécifique est la moyenne de (d₁−d̄₁)(d₂−d̄₂) divisée par celle de d₁d₂. Elle vaut environ 7,55 % sur cette grille. L’intervalle descriptif de 4,36 à 10,48 % utilise 5 000 rééchantillonnages de familles. Ce diagnostic suppose des répétitions indépendantes conditionnellement à la famille et un dénominateur positif. Il n’est ni un pourcentage universel ni un seuil de sélection du futur support. La moyenne des prévisions sur trois charges est un diagnostic d’évaluateur avec information supplémentaire.

## Liens méthodologiques

- [MuJoCo · glissière, amortissement et compensation de gravité](https://mujoco.readthedocs.io/en/3.10.0/XMLreference.html#body-joint)
- [MuJoCo · forces généralisées appliquées](https://mujoco.readthedocs.io/en/stable/programming/simulation.html)
- [MuJoCo · paramètres de contact](https://mujoco.readthedocs.io/en/stable/modeling.html#solver-parameters)
- [Modèle linéaire standard · branche de Maxwell](https://doc.comsol.com/6.3/doc/com.comsol.help.sme/sme_ug_solid.07.016.html)
- [Étude 01 · simulation existante](https://github.com/CLMNTGQ/Physical-JEPA/blob/f0beef4bfb9c77354e22e642ba87cbbb131c1405/experiments/microduck/simulator.py)
- [Étude 02 · résultats et diagnostics antérieurs](https://github.com/CLMNTGQ/probe-or-step/blob/1ede4a77e0801ad70da5bab1c643a582630af1ee/sweep/README.md)
