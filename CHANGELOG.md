# Changelog

### 1.2.1

* Ajoute les références légales (Journal officiel du Mali) aux paramètres de l'assurance maladie
  obligatoire (loi n°09-015, décret n°10-578) et de la cotisation emploi ANPE/ONEF
  (ordonnance n°2020-015). Valeurs inchangées ; la date de départ 1950 des barèmes AMO est
  signalée comme conventionnelle.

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
