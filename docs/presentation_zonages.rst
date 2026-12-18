==============================================
Bloc de présentation des fiches zonage (/area)
==============================================

Chaque fiche zonage (``/area/<id_area>``) affiche un bloc « Présentation générale »
si ``AFFICHAGE_TAB_AREA_GENERAL_PRESENTATION = True`` (valeur par défaut) et que la
colonne ``description`` de la zone est renseignée.

Tout le contenu (texte, image principale, liens vers le site web, documents...) est
saisi en **HTML** dans ``ref_geo.l_areas.description`` (base GeoNature), exposée à
l'atlas par ``atlas.vm_l_areas``. Aucune autre table ni vue n'est nécessaire.

Modèle HTML conseillé
=====================

Les classes ``area_presentation_*`` sont mises en forme par
``atlas/static/css/areaSheet.css`` : image à gauche, texte et liens à droite,
empilés sur mobile.

.. code-block:: html

    <div class="area_presentation_body">
      <figure class="area_presentation_image">
        <img src="https://exemple.org/photo.jpg" alt="Vue du marais au printemps">
        <figcaption>© Jean Dupont</figcaption>
      </figure>
      <div class="area_presentation_text">
        <p>Le marais de ... est un site remarquable pour ...</p>
        <ul class="area_presentation_links">
          <li><a href="https://exemple.org" target="_blank" rel="noopener">Site officiel</a></li>
          <li><a href="https://exemple.org/plan.pdf" target="_blank" rel="noopener">Plan de gestion (PDF)</a></li>
        </ul>
      </div>
    </div>

Une image hébergée sur le serveur de l'atlas peut être placée dans
``atlas/static/custom/images/`` et appelée avec ``src="/static/custom/images/marais.jpg"``.

Toute autre balise HTML reste utilisable : les images sont redimensionnées pour ne
pas dépasser la largeur du bloc.

.. warning::

    Le HTML est affiché tel quel (filtre ``safe``). Seules des personnes de
    confiance doivent pouvoir modifier ``ref_geo.l_areas.description``.

Mise à jour du contenu
======================

Exemple de requête (base GeoNature) :

.. code-block:: sql

    UPDATE ref_geo.l_areas
    SET description = '<div class="area_presentation_body">...</div>'
    WHERE id_area = 123;

Puis, dans la base de l'atlas :

.. code-block:: sql

    REFRESH MATERIALIZED VIEW CONCURRENTLY atlas.vm_l_areas;

Personnaliser l'affichage
=========================

Le gabarit est ``atlas/templates/areaSheet/descArea.html`` et le style
``atlas/static/css/areaSheet.css`` (classes ``area_presentation*``). Après une
mise à jour du code, redémarrer l'application
(``sudo systemctl restart geonature-atlas``).
