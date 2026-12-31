# Changelog

### 3.4.0 - [#101](https://github.com/openfisca/openfisca-mali/pull/101)

* Évolution du système socio-fiscal (impôt sur les revenus fonciers, impôt sur les revenus de valeurs mobilières).
* Périodes concernées : IRF à partir de 1998, IRVM à partir de 1999.
* Zones impactées : `variables/prelevements_obligatoires/impots_directs.py`, `variables/revenus.py`, `inversion.py`,
  `parameters/prelevements_obligatoires/impots_directs/impot_revenus_fonciers.yaml`, `.../impot_revenus_valeurs_mobilieres.yaml`.
* Détails :
  - Nouvelles variables `impot_revenus_fonciers` (IRF) et `impot_revenus_valeurs_mobilieres` (IRVM), individuelles, annuelles,
    ajoutées à `impot_revenu` et donc à `impots_directs` (openfisca/openfisca-ceq-afrique-ouest#3, point 2 ; issue #98).
  - IRF : taux proportionnel sur le revenu brut foncier, 15 % (dur, semi-dur) et 10 % (banco) dès le 01/01/1998 (loi n°99-011 du
    01/04/1999, art. 102 nouveau du CGI ; effet sur les revenus fonciers perçus en 1998, art. 2 ; J.O. n°10 du 10/05/1999) ;
    12 % et 8 % dès le 01/01/2012 : **date non établie au J.O., source DGI consolidée** (art. 22 annoté « L.F. 2012 », loi
    n°2011-078 du 23/12/2011 ; taux confirmés par l'annexe des dépenses fiscales du PLF 2026). Entrée `immeuble_loue_en_banco`
    (faux par défaut : taux du dur).
  - IRVM : taux de la loi n°99-011 (art. 124 et 125 nouveaux, effet au 01/01/1999), toujours en vigueur (art. 42 du CGI consolidé) :
    dividendes 10 %, obligations des sociétés 13 %, dépôts et comptes courants 9 %, lots 15 %, autres revenus 18 %. Entrée
    `categorie_revenus_capitaux` (défaut : dividendes, décision Q432 b du 31/12/2026, l'enquête ne distinguant pas les titres).
  - Inversion : `revenu_foncier_brut` = `revenu_locatif` / (1 − t) et `autres_revenus_du_capital_brut` =
    `autres_revenus_du_capital` / (1 − t) remplacent brut = net ; en calcul direct, ces deux variables deviennent des entrées.
  - Limites : taux des L.F. 2012 et 2013 (dividendes de sociétés cotées 7 %, obligations 6 %, obligations publiques 3 % ou 0 %)
    non modélisés (partage entre les deux lois non établi) ; exonérations de l'IRVM (livrets d'épargne, obligations publiques à
    plus de dix ans) et arrondi de la base de l'IRF aux mille francs non modélisés.
  - Tests : `tests/formulas/impots_revenus_capital_foncier.yaml`.

### 3.3.0 - [#99](https://github.com/openfisca/openfisca-mali/pull/99)

* Évolution du système socio-fiscal (impôt synthétique des exploitants individuels).
* Périodes concernées : à partir de 1999 (grilles 1999, 2008, 2010 ; plafond de 50 M F dès 2014 ; taux de 3 % dès 2015).
* Zones impactées : `variables/prelevements_obligatoires/impots_directs.py`, `parameters/prelevements_obligatoires/impots_directs/impot_synthetique_*`.
* Détails :
  - Nouvelle variable `impot_synthetique` (individu, annuelle), ajoutée à `impots_directs`. Entrées : `chiffre_affaires_annuel_ht`
    (assiette), `activite_impot_synthetique` (commerçant ou revendeur / artisan), `nombre_ouvriers` (artisans), `premiere_annee_activite`.
  - Forfait libératoire par tranche de chiffre d'affaires (commerçants, revendeurs) ou par nombre d'ouvriers (artisans) :
    loi n°99-011 du 1er avril 1999, art. 173 à 177 (J.O. n°10 du 10/05/1999), effet au 01/01/1999 (art. 2) ; loi n°08-009 du 28/02/2008,
    art. 74 nouveau du CGI (J.O. n°13 du 28/03/2008) ; loi n°10-014 du 31/05/2010, art. 74 nouveau (J.O. n°28 du 09/07/2010, artisans ;
    grille des commerçants inchangée). Dates des valeurs : 01/01/1999, 28/03/2008, 09/07/2010 (date du J.O., aucune clause d'effet lue).
  - Plafond du chiffre d'affaires (`impot_synthetique_plafond_ca`) : 30 M F (art. 174 de 1999), puis 50 M F ; au-delà, impôt synthétique nul
    (bénéfice réel). Taux de 3 % du chiffre d'affaires (`impot_synthetique_taux`) et exonération de la première année civile d'activité
    (`impot_synthetique_exoneration_premiere_annee`) : **date non établie au J.O., source DGI consolidée** (CGI, art. 70 à 74 annotés
    « L.F. 2014 » et « L.F. 2015 » ; seuil de 50 M F attribué à l'ordonnance n°2013-021/P-RM du 03/12/2013 par l'annexe fiscale du PLF 2017,
    p. 251). Hypothèses de date : seuil de 50 M F et exonération au 01/01/2014, taux de 3 % au 01/01/2015.
  - Limites : sans variable de zone, le tarif des revendeurs retient la 1re zone de 1999 (montants identiques à ceux de 2008) ; ateliers de
    couture et activités à tarif propre non modélisés ; tarif de 2006-2007 non lu (grille de 1999 présumée reconduite) ; période annuelle
    évaluée au 1er janvier (2008 : grille de 1999 ; 2010 : grille de 2008 pour les artisans).
  - Tests : `tests/formulas/impot_synthetique.yaml` ; années 2010 et 2014 ajoutées au balayage `tests/test_years.py`.

### 3.2.3

* Changement technique.
* Détails :
  - Test par année (`tests/test_years.py`) : `impots_indirects` n'est plus exclue. Le test déclare `tva` et
    `droits_douane` comme entrées du ménage (nulles par défaut) quand le système ne les définit pas (elles
    viennent d'openfisca-ceq-afrique-ouest) ; la formule est ainsi calculée pour chaque année et chaque mode.

### 3.2.2 - [#96](https://github.com/openfisca/openfisca-mali/pull/96)

* Amélioration de la législation (datation des cotisations sociales du secteur privé).
* Périodes concernées : avant le 26/11/2010 (AMO) et avant le 24/12/2020 (cotisation emploi).
* Zones impactées : `parameters/prelevements_obligatoires/prelevements_sociaux/{maladie,anpe}`.
* Détails :
  - AMO (salarié 3,06 %, employeur 3,5 %) : la série commence le 26/11/2010, date de publication au J.O. n°48
    du décret n°10-578/P-RM du 26/10/2010 (art. 3 à 7 ; loi n°09-015 du 26/06/2009), au lieu de 1950-01-01.
  - Cotisation patronale ANPE/ONEF (1 %) : la série commence le 24/12/2020, ordonnance n°2020-015/PT-RM
    (art. 1er à 3 et 8 ; J.O. n°35 du 28/12/2020), au lieu de 1950-01-01.
  - Avant ces dates, le barème est vide : cotisation nulle calculée (aucun taux établi au corpus).
  - Références (`metadata.reference`, `official_journal_date`) ajoutées. Les taux retraite (3,6 % / 5,4 %) et
    prestations familiales (8 %) restent datés de 1950-01-01 : aucun texte lu ne les date (Code de prévoyance
    sociale de 1999 hors corpus) ; limite signalée dans `documentation`.

### 3.2.1

* Correction d'un crash.
* Périodes concernées : toutes.
* Zones impactées : `variables/revenus.py`, `tests/test_years.py`.
* Détails :
  - En mode inversion (par défaut), `pension_retraite_brut`, `revenu_non_salarie_brut`, `revenu_foncier_brut`
    et `autres_revenus_du_capital_brut` lisaient des revenus nets que le modèle ne définissait pas
    (`VariableNotFoundError` pour toute année). Ces quatre entrées sont désormais définies (sans formule),
    comme dans openfisca-senegal ; aucune valeur ne change.
  - Nouveau test `test_years.py` (gabarit du socle public-policy-guides, convention « tests-modeles ») : chaque
    variable à formule calcule pour chaque année d'enquête et de cas type (2007 à 2026), dans les deux modes et
    pour trois compositions de ménage. `impots_indirects` en est exclue : elle lit `tva`, fournie par
    openfisca-ceq-afrique-ouest.

### 3.2.0

* Amélioration de la législation (droits de douane).
* Périodes concernées : à partir du 1er janvier 2000.
* Zones impactées : `parameters/prelevements_obligatoires/impots_indirects/droits_douane.yaml`.
* Détails :
  - Prélèvement communautaire de solidarité de l'UEMOA : 1 % au 1er janvier 2000 (Acte additionnel n°07/99,
    art. 1er et 2) au lieu de la date conventionnelle de 2007, puis **0,8 % à compter du 1er juillet 2017**
    (Acte additionnel n°03/2017/CCEG/UEMOA), taux maintenu en 2019 (n°01/2018) et depuis 2020 (n°01/2019).
    Le modèle gardait à tort 1 % après juin 2017. Aucune formule ne lit ce paramètre.

### 3.1.0

* Amélioration de la législation (droits de douane).
* Périodes concernées : à partir du 1er janvier 2000.
* Zones impactées : `parameters/prelevements_obligatoires/impots_indirects/droits_douane.yaml`.
* Détails :
  - Les quatre bandes du tarif extérieur commun de l'UEMOA (0, 5, 10 et 20 %) et la redevance statistique
    (1 %) prennent effet au 1er janvier 2000 au lieu de la date conventionnelle du 1er janvier 2007 :
    règlement n°02/97/CM/UEMOA du 28 novembre 1997, art. 7, 8 et 14 ; taux de la redevance maintenu par le
    règlement n°02/2000/CM/UEMOA. Les valeurs sont inchangées ; elles sont désormais définies de 2000 à 2006.
  - Le prélèvement communautaire de solidarité reste à la date conventionnelle de 2007 : institué à 0,5 % par
    l'Acte additionnel n°04/96 (art. 16), l'acte qui le porte à 1 % n'est pas établi.
  - Références : la bande de 35 % et le prélèvement communautaire de la CEDEAO citent aussi le Code des douanes
    (loi n°2022-013 du 23 juin 2022, art. 5 à 7) ; le nœud `droits_douane` cite ses trois sources.

### 3.0.2

* Métadonnées seulement ; valeurs et résultats inchangés.
* Détails : la référence du nœud `droits_douane` citait deux pages des douanes du Sénégal (douanes.sn) ; elle
  renvoie désormais à la source malienne déjà citée par les sous-paramètres (OMC, WT/TPR/S/362, annexe 5 – Mali).

### 3.0.1

* Métadonnées seulement ; valeurs et résultats inchangés.
* Détails : rend les paramètres lisibles par l'explorateur de législation de LexImpact (openfisca-json-model),
  en vue de parameters.ml.tax-benefit.org.
  - `units.yaml` : unités des paramètres (`/1`, `currency` en francs CFA, `hour`, `year`, `month`, `day`).
  - `index.yaml` : un titre pour chacun des 8 dossiers qui n'en avaient pas.
  - `impots_indirects/index.yaml` : `description_en` (refusé par json-model) devient `label_en` ; « Impôts
    indirects ».
  - `droits_douane` : le `href` du nœud devient `reference`.

### 3.0.0

* Évolution technique (incompatible).
* Détails :
  - Le modèle ne charge plus de données d'enquête : retrait de `input_data_builder`, `survey_scenarios`, du test
    `test_survey_scenario_from_stata_data`, des données de test `tests/data` (générateur et `.dta` factices) et de
    l'extra `survey`.
  - La préparation des données d'enquête (EMOP 2011, EHCVM 2021) vit dans
    [openfisca-ceq-afrique-ouest](https://github.com/openfisca/openfisca-ceq-afrique-ouest).
  - Paramètre `coicop` de `CountryTaxBenefitSystem` sans effet (défaut `False`, avertissement de dépréciation si `True`) : le crochet importait un module retiré d'openfisca-ceq >= 3 et ne faisait plus rien ; les variables COICOP sont ajoutées par openfisca-ceq-afrique-ouest. Extra `ceq` retiré.

### 2.6.0

* Évolution du système socio-fiscal.
* Périodes concernées : à partir du 1er janvier 2008.
* Zones impactées :
  - `parameters/prelevements_obligatoires/impots_directs/reduction_points_employe.yaml`
  - `variables/prelevements_obligatoires/impots_directs.py`
  - `inversion.py`
* Détails :
  - Modélise la réduction de deux points de la loi n°08-002 du 8 février 2008 (CGI art. 12 A et 12 B,
    J.O. n°09 du 29 février 2008, p. 324), à compter du 1er janvier 2008 : impôt dû = impôt liquidé
    (barème, après réduction pour charge de famille) − 2 % du revenu imposable, borné à zéro (le texte
    ne règle pas le taux réel inférieur à deux points).
  - Nouvelles variables `impot_liquide` et `reduction_points_employe` ; `impot_traitement_salaire`
    en est la différence.
  - L'inversion net → brut (`salaire_brut`) tient compte de la réduction.
  - Tests mis à jour (impôt des cas types et des tests YAML postérieurs à 2007).

### 2.5.2

* Amélioration technique.
* Détails :
  - Retire les derniers restes de CircleCI : le test `test_survey_scenario` est sauté en intégration continue d'après la variable `CI` (positionnée par GitHub Actions) au lieu de `CIRCLECI` ; la consigne de `CONTRIBUTING.md` pour tester une branche d'OpenFisca-Core passe de `circle.yml` à `uv add` sur `pyproject.toml`.

### 2.5.1

* Ajoute un test du barème de l'impôt sur les traitements et salaires pour 2012 (seuil de 2 400 000 FCFA en vigueur depuis la loi n°99-011). Aucun paramètre modifié.

### 2.5.0

* Évolution du système socio-fiscal et amélioration technique.
* Périodes concernées : à partir du 5 juillet 2004.
* Zones impactées :
  - `parameters/marche_travail/smig_mensuel.yaml`
  - `cas_types/`
* Détails :
  - Ajoute le SMIG mensuel : 28 460 F CFA (décret n°04-253/P-RM), 35 000 F CFA au 1er janvier 2015 et
    40 000 F CFA au 1er janvier 2016 (décret n°2015-0363/P-RM).
  - Ajoute le module `openfisca_mali.cas_types` : cas types canoniques (`canoniques.yaml`, 5 ménages
    définis en multiples du SMIG), `definitions`, `valider`, `smig_mensuel` et `situation(nom, annee,
    tax_benefit_system, **modifications)`, au même schéma qu'openfisca-senegal (lu par
    openfisca-ceq-afrique-ouest).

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
