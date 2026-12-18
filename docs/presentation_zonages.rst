==============================================
Bloc de présentation des fiches zonage (/area)
==============================================

Chaque fiche zonage (``/area/<id_area>``) peut afficher un bloc « Présentation générale »
composé de :

- une **image principale** (avec texte alternatif et crédit),
- une **description** (HTML),
- une liste de **liens** (site web officiel, documents...).

Le bloc s'affiche si ``AFFICHAGE_TAB_AREA_GENERAL_PRESENTATION = True`` (valeur par défaut)
et qu'au moins une de ces informations est renseignée.

Où stocker les informations
===========================

Tout se renseigne dans la table ``ref_geo.l_areas`` de **GeoNature** (base mère) :

- ``description`` (texte) : la description de la zone. Le HTML est accepté
  (paragraphes, gras, listes...). Elle est déjà exposée par ``atlas.vm_l_areas``.
- ``additional_data`` (jsonb) : l'image et les liens, sous une clé ``atlas``
  (pour ne pas entrer en conflit avec d'autres usages de cette colonne) :

.. code-block:: json

    {
      "atlas": {
        "image": {
          "url": "https://exemple.org/photo.jpg",
          "alt": "Vue du marais au printemps",
          "credit": "© Jean Dupont"
        },
        "links": [
          {"label": "Site officiel", "url": "https://exemple.org"},
          {"label": "Plan de gestion (PDF)", "url": "https://exemple.org/plan.pdf"}
        ]
      }
    }

``image.url`` peut être :

- une URL absolue (``https://...``) ;
- un simple nom de fichier (``marais.jpg``) : le fichier est alors cherché dans
  ``atlas/static/custom/images/``.

Seuls les liens en ``http://``, ``https://`` ou commençant par ``/`` sont affichés.

Exemple de requête (à exécuter dans la base GeoNature) :

.. code-block:: sql

    UPDATE ref_geo.l_areas
    SET description = '<p>Le marais de ... est un site remarquable pour ...</p>',
        additional_data = COALESCE(additional_data, '{}'::jsonb) || jsonb_build_object('atlas', '{
            "image": {"url": "marais.jpg", "alt": "Vue du marais", "credit": "© Jean Dupont"},
            "links": [{"label": "Site officiel", "url": "https://exemple.org"}]
        }'::jsonb)
    WHERE id_area = 123;

Vue matérialisée
================

La description et ``additional_data`` sont exposées à l'application par
``atlas.vm_l_areas`` (``data/atlas/02.ref_geo.sql``). Après une modification
dans GeoNature, rafraîchir cette vue :

.. code-block:: sql

    REFRESH MATERIALIZED VIEW CONCURRENTLY atlas.vm_l_areas;

Mise à jour d'un atlas déjà installé
====================================

La colonne ``additional_data`` a été ajoutée à ``atlas.vm_l_areas``. Une vue
matérialisée ne pouvant pas recevoir de nouvelle colonne, il faut la recréer.
Comme ``atlas.vm_observations`` et les vues de statistiques des zonages en
dépendent, le plus simple est de relancer l'installation de la base de l'atlas
(le schéma ``atlas`` est supprimé puis recréé à partir de GeoNature) :

.. code-block:: bash

    cd /home/<user>/GeoNature-atlas
    ./install/install_db.sh

Puis redémarrer l'application (``sudo systemctl restart geonature-atlas``).

Tant que ``atlas.vm_l_areas`` n'a pas été recréée, la fiche zonage renvoie une
erreur : faire la mise à jour de la base en même temps que celle du code.

Personnaliser l'affichage
=========================

Le gabarit est ``atlas/templates/areaSheet/descArea.html`` et le style
``atlas/static/css/areaSheet.css`` (classes ``area_presentation*``).
