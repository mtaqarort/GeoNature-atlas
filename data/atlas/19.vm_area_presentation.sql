-- +-----------------------------------------------------------------------------------------------+
-- vm_area_presentation
--
-- Bloc de présentation des fiches zonage (/area/<id_area>) : image principale et liens.
-- Le texte de présentation reste dans ref_geo.l_areas.description (déjà exposé par atlas.vm_l_areas).
-- L'image et les liens sont lus dans ref_geo.l_areas.additional_data (jsonb), sous la clé "atlas",
-- pour ne pas entrer en conflit avec d'autres usages de cette colonne :
--
--   {
--     "atlas": {
--       "image": {
--         "url": "https://exemple.org/photo.jpg",   -- URL absolue, ou nom de fichier
--                                                    -- placé dans atlas/static/custom/images/
--         "alt": "Vue du marais",
--         "credit": "© Jean Dupont"
--       },
--       "links": [
--         {"label": "Site officiel", "url": "https://exemple.org"},
--         {"label": "Plan de gestion", "url": "https://exemple.org/plan.pdf"}
--       ]
--     }
--   }
--
-- Exemple de mise à jour (dans la base GeoNature) :
--   UPDATE ref_geo.l_areas
--   SET additional_data = COALESCE(additional_data, '{}'::jsonb) || jsonb_build_object('atlas', '{...}'::jsonb)
--   WHERE id_area = 123;

CREATE MATERIALIZED VIEW atlas.vm_area_presentation AS
    SELECT
        a.id_area,
        NULLIF(TRIM(a.additional_data #>> '{atlas,image,url}'), '') AS image_url,
        NULLIF(TRIM(a.additional_data #>> '{atlas,image,alt}'), '') AS image_alt,
        NULLIF(TRIM(a.additional_data #>> '{atlas,image,credit}'), '') AS image_credit,
        CASE
            WHEN jsonb_typeof(a.additional_data #> '{atlas,links}') = 'array'
                THEN a.additional_data #> '{atlas,links}'
            ELSE '[]'::jsonb
        END AS links
    FROM ref_geo.l_areas AS a
        JOIN atlas.vm_l_areas AS vla ON vla.id_area = a.id_area
    WHERE jsonb_typeof(a.additional_data -> 'atlas') = 'object'
WITH DATA;

CREATE UNIQUE INDEX ON atlas.vm_area_presentation
    USING btree (id_area);

GRANT SELECT ON TABLE atlas.vm_area_presentation TO :reader_user ;
