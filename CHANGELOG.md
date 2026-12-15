# Changelog

### 3.0.0

* Évolution technique (incompatible).
* Détails :
  - Nouveau module `openfisca_mali.data` : préparation des données de l'EMOP 2011 en Python, réplique des do-files
    TaxIneq (AFD, 2020) `2a-gen-cons-data.do` (consommation) et `2b-gen-inc-data.do` (revenus harmonisés), à partir
    des fichiers bruts de l'INSTAT (sous licence, jamais dans le dépôt : chemin donné à la commande).
    Commande : `python -m openfisca_mali.data produire --enquete <DONNEES> --sortie <dossier à créer>` ; écrit
    `TaxeIneq_prdt_MLI.dta`, `TaxeIneq_inc_harm_MLI.dta` et une fiche (empreintes, version, graine).
  - Comparaison aux fichiers Stata livrés (tests sautés sans les données) : consommation, 711 936 lignes appariées,
    706 509 montants strictement égaux, les 5 427 restants (loyer imputé par moindres carrés) à moins de 2e-7 FCFA ;
    revenus, 78 140 individus, 26 colonnes sur 27 strictement égales et la consommation du ménage à moins de
    2e-7 FCFA, CONDITIONNELLEMENT aux revenus imputés par tirage, repris du fichier livré dans le test.
  - Revenus d'activité imputés (8 315 activités principales, 1 151 secondaires) : la commande les tire avec numpy
    selon la loi du do-file (le `rnormal` de Stata n'est pas reproductible) ; les totaux pondérés des revenus
    d'activité s'écartent alors de ceux du fichier livré (de -5 % à +13 % selon la colonne pour la graine 150 ;
    jusqu'à 13 % d'écart-type entre graines pour les salaires formels).
  - Retrait de `input_data_builder`, `survey_scenarios`, de leurs données factices et de leur test (lisaient des
    fichiers `TaxeIneq_prep_inc_*` qui n'existent plus) ; extra `survey` remplacé par `data` (pandas seul).

### 2.4.0

* Évolution du système socio-fiscal.
* Périodes concernées : à partir du 1er avril 1999.
* Zones impactées :
  - `parameters/prelevements_obligatoires/impots_indirects/iscp.yaml`
  - `parameters/prelevements_obligatoires/impots_indirects/droits_douane.yaml`
  - `parameters/prelevements_obligatoires/impots_directs/impot_societes.yaml`
  - `parameters/prelevements_obligatoires/impots_directs/taxe_fonciere.yaml`
  - tous les fichiers de paramètres dont une référence cite un J.O. daté
* Détails :
  - Ajoute les taux d'ISCP, sourcés au Journal officiel du Mali, des produits absents du modèle :
    noix de cola (20 % depuis 1999), eaux sucrées ou aromatisées (10 % en 2001, 12 % en 2018,
    10 % en 2022), jus de fruits et sirops (12 % depuis 2015), et, depuis le décret n°2022-0555,
    bouillons alimentaires, café et produits de beauté (10 %).
  - Ajoute le prélèvement communautaire de la CEDEAO (0,5 %, attesté au 1er janvier 2015).
  - Convention de date : clause d'effet du texte quand elle existe ; à défaut, impôt annuel sur
    les revenus ou bénéfices → 1er janvier de l'année des revenus visés ; impôt sur la
    consommation ou les transactions (TVA, ISCP, douane, enregistrement) et décret sans clause →
    publication au J.O. La date de signature reste dans le titre de la référence ; la date de
    publication est notée dans `metadata.official_journal_date` (format de baremes-ipp-yaml),
    ajouté à toutes les références qui citent un J.O. daté.
  - Redate en conséquence les valeurs d'ISCP existantes (PR n°79), jusqu'ici à la date de
    signature des décrets : 14/07/2000 → 10/09/2000 (décret n°00-330), 05/06/2002 → 31/07/2002
    (n°02-329), 27/01/2005 → 20/05/2005 (n°05-036), 13/06/2012 → 15/06/2012 (n°2012-278),
    18/03/2015 → 10/04/2015 (n°2015-0188), 06/08/2015 → 04/09/2015 (n°2015-0548, l'ordonnance
    n°2015-024 renvoyant les taux à ce décret), 21/09/2018 → 29/10/2018 (n°2018-0738),
    20/09/2022 → 30/09/2022 (n°2022-0555). Le 1er avril 1999 (loi n°99-012, effet à la
    promulgation, art. 3) est inchangé.
  - Impôt sur les sociétés : 35 % de la loi n°02-005 au 1er janvier 2002 (bénéfices 2002) au lieu
    du 31 janvier 2002. Taxe foncière : taux de 3 % au 1er janvier 2011 (base de l'imposition
    2012) au lieu du 2 septembre 2011 ; la répartition du produit reste datée du J.O.

### 2.3.0

* Évolution du système socio-fiscal.
* Périodes concernées : à partir du 1er janvier 1998.
* Zones impactées :
  - `parameters/prelevements_obligatoires/impots_directs/impot_societes.yaml`
  - `parameters/prelevements_obligatoires/impots_directs/taxe_fonciere.yaml`
  - `parameters/prelevements_obligatoires/droits_enregistrement/`
* Détails :
  - Ajoute, sourcés au Journal officiel du Mali, des paramètres sans variable à ce jour :
    - impôt sur les sociétés : taux de 35 % et minimum forfaitaire de 0,75 % du chiffre d'affaires
      (loi n°99-011, loi n°02-005) ;
    - taxe foncière : taux de 3 % (loi n°2011-034) et répartition du produit entre commune, cercle
      et région (loi n°2011-036, ordonnance n°2026-022) ;
    - droits d'enregistrement et de timbre : mutations d'immeubles (15 % et 7 %), barème des
      logements (loi n°01-105), baux (3 %), droit fixe des actes de sociétés (6 000 FCFA), timbre
      proportionnel (0,60 % et 0,33 %, 2015) et timbre à l'exportation (1,2 % et 0,6 %, 2025).
  - Dates d'effet : clause d'effet du texte quand elle existe ; à défaut, date de publication au
    J.O. (la date de signature figure dans la référence).

### 2.2.0

* Évolution du système socio-fiscal.
* Périodes concernées : à partir du 1er janvier 1999.
* Zones impactées :
  - `parameters/prelevements_obligatoires/impots_directs/impot_traitement_salaire.yaml`
  - `parameters/reductions_pour_charge_de_famille/*.yaml`
  - `parameters/prelevements_obligatoires/impots_indirects/tva.yaml`
  - `parameters/prelevements_obligatoires/impots_indirects/droits_douane.yaml`
* Détails :
  - Date et source les paramètres portant des dates conventionnelles :
    - barème de l'ITS et réductions pour charge de famille au 1er janvier 1999 (loi n°99-011,
      J.O. n°10 du 10 mai 1999), au lieu du 1er janvier 2011 ;
    - taux normal de TVA (18 %) au 1er avril 1999 (loi n°99-012, art. 517, J.O. n°11 du 20 mai 1999),
      au lieu du 1er janvier 1999 ;
    - taux réduit de TVA (5 %) au 1er janvier 2012 (loi de finances n°2011-078, d'après OMC,
      WT/TPR/S/362, p. 347), au lieu du 1er janvier 1999 ;
    - bande de 35 % du droit de douane au 1er janvier 2015 (TEC CEDEAO, d'après OMC, WT/TPR/S/362,
      p. 347), au lieu du 1er janvier 2007.
  - Corrige le seuil de 2 400 000 FCFA du barème de l'ITS, daté par erreur du 1er janvier 2018, qui
    remplaçait à partir de 2018 le seuil de 2 384 195 FCFA de la loi n°2016-010.
  - Signale comme conventionnelles les dates des autres bandes du droit de douane, de la redevance
    statistique et du prélèvement communautaire de solidarité.

### 2.1.1

* Amélioration technique.
* Détails :
  - Mise à jour du verrou `uv.lock` (correctifs de sécurité) : OpenFisca-Core 46.1.1, pytest 9.2.0, pyarrow 25.0.1, OpenFisca-CEQ 2.0.1, OpenFisca-Survey-Manager 6.7.1.

### 2.1.0

* Évolution du système socio-fiscal.
* Périodes concernées : à partir du 1er avril 1999.
* Zones impactées : `parameters/prelevements_obligatoires/impots_indirects/iscp.yaml`.
* Détails :
  - Date et source sur le Journal officiel du Mali les taux de l'impôt spécial sur certains produits (ISCP).
  - Corrige les taux 1999-2014 (alcools, tabacs) et 2022 (boissons non alcoolisées 15 %, tabacs 37 %,
    cigarettes de gamme 3 27 %, véhicules de tourisme 10 %).
  - Ajoute l'historique des armes et munitions (1999), des sachets plastiques, marbres et or (2012) et des
    véhicules de tourisme (1999, 2000, 2012, 2018).
  - Retire les taux de 10 % datés du 1er janvier 1999, sans texte.

### 2.0.0

* Amélioration technique. **Rupture de compatibilité** : Python 3.11 ou plus récent, OpenFisca-Core 43 ou plus récent.
* Détails :
  - Empaquetage par `pyproject.toml` (hatchling) au lieu de `setup.py` ; `uv.lock` versionné.
  - Intégration continue par GitHub Actions au lieu de CircleCI, sur le patron d'openfisca-tunisia : construction,
    lint (ruff, yamllint), pytest et tests YAML sous Python 3.11 et 3.12 avec OpenFisca-Core minimal (43.0.0) et
    maximal, contrôle du numéro de version et du CHANGELOG, publication sur PyPI et étiquette git sur `master`.
  - Lint par ruff au lieu de flake8 et autopep8.
  - `MaliSurveyScenario` porté sur `ReformScenario` d'OpenFisca-Survey-Manager 6 (fichiers Stata lus par pandas) ;
    `input_data_builder` lit `openfisca_survey_manager.paths`.
  - Données de test factices localisées sans `pkg_resources`.
  - Extras : `survey` (OpenFisca-Survey-Manager, pandas, scipy), `ceq` (openfisca-ceq >= 1.0.1), `dev`.

### 1.2.0 - [#51](https://github.com/openfisca/openfisca-mali/pull/51)

* Évolution du système socio-fiscal.
* Périodes concernées : toutes.
* Zones impactées : `parameters/prelevements_obligatoires/impots_indirects/tva.yaml`.
* Détails :
  - Ajout du taux réduit de tva

### 1.1.8 - [#50](https://github.com/openfisca/openfisca-mali/pull/50)

* Adapte aux nouvelles version de openfisca-ceq

### 1.1.7 - [#49](https://github.com/openfisca/openfisca-mali/pull/49)

* Utilise la CI de openfisca-france

### 1.1.6 - [#35](https://github.com/openfisca/openfisca-mali/pull/35)

* Adapte aux nouvelles version de openfisca-core et openfisca-survey-manager

### 1.1.5 - [#29](https://github.com/openfisca/openfisca-mali/pull/29)

* Évolution du système socio-fiscal.
* Périodes concernées : toutes.
* Zones impactées : `prelevements_obligatoires/impots_directs.`.
* Détails :
    * Ajoute `conjoint_a_des_revenus`
    * Ajoute `repartition_parents`
    * Améliore `reduction_charge_famille`

### 1.1.4 - [#2X](https://github.com/openfisca/openfisca-mali/pull/2X)

* Changement mineur.
* Détails :
  - Mets à jour la dépendance de openfisca-survey-manager

### 1.1.3 - [#27](https://github.com/openfisca/openfisca-mali/pull/27)

* Changement mineur.
* Détails :
  - Changement de version pour déployer le paquet

### 1.1.2 - [#24](https://github.com/openfisca/openfisca-mali/pull/24)

* Évolution du système socio-fiscal.
* Périodes concernées : toutes.
* Zones impactées : `prelevements_obligatoires/impots_directs.`.
* Détails :
  * Ajoute `impot_brut`
  * Ajoute `nombre_enfant_a_charge`
  * Ajoute `reduction_charge_famille`
  * Améliore `impot_traitement_salaire`

### 1.1.1 - [#14](https://github.com/openfisca/openfisca-mali/pull/14)

* Amélioration technique.
* Détails :
  - Abandon de la version Python 2

## 1.1.0 - [#14](https://github.com/openfisca/openfisca-mali/pull/14)

* Amélioration technique.
* Détails :
  - Création du MaliSurveyScenario capable de charger des données depuis des fichiers stata.

# 1.0.0 - [#8](https://github.com/openfisca/openfisca-mali/pull/8)

* Ajoute `impot_traitement_salaire`
* Détails: configuration de CircleCI


## 0.0.8 - [#8](https://github.com/openfisca/openfisca-mali/pull/8)

* Amélioration technique
* Détails: configuration de CircleCI
