# Fuheis Master QGIS Workspace — All 3 Zones (Live-Linked 2D + 3D)
**المشروع الجماعي الموحّد للفحيص — الأردن (`EPSG:32636`)**

بنية عمل جماعي احترافية على **GitHub** بحيث يكون لكل عضو زون وملف تعديلات مستقل، **وأي تعديل يحفظه أي زميل في ملف زونه يظهر تلقائياً في الملف الرئيسي `Fuheis_Master_AllZones.qgz` بدون أي نسخ يدوي أو تعارضات!**

---

## Live 3D Web Atlas (Generated Directly from QGIS)
**🌐 افتح الأطلس ثلاثي الأبعاد التفاعلي مباشرة من المتصفح:** https://zaidalqawasmi41-oss.github.io/fuheis-master-qgis/
*(أو افتح الملف المحلي `docs/index.html` — مبني مباشرة من `Zone03_design.gpkg` و `05_ibrahim_hillside_v6/Ibrahim_Fuheis_v6.gpkg` والـ DEM، ويمكن إعادة توليده بأي وقت عبر `docs/build_atlas_from_qgis.py`!)*

---

## Urban Retopology — Zone 03 Eco-Adventure (Sheets 00, 25 & 38A + Case Studies)

### Sheet 25 — Two Bends in the Trail Network (Valence-3 & Valence-5 Topological Poles)
![Zone 03 Retopology Poles and Bends](exports/Zone03_Sheet25_Retopology_Poles_Bends.png)

### Sheet 00 — How We Used GIS (5-Layer Exploded Stack)
![Zone 03 GIS Exploded Stack](exports/Zone03_Sheet00_GIS_Exploded_Stack.png)

### Sheet 38A — How the Mountain Shaped Zone 03 (4-Step Process)
![Zone 03 Urban Retopology Process](exports/Zone03_Urban_Retopology_Process.png)

- **288** خلية رباعية منتظمة (`Blender-Grade All-Quad Mesh`) بزاوية وسطية **`89.5°`** بدون أي شرائح مضغوطة أو استطالة على الحدود (`retopo_mesh_quads`)
- **أقطاب طوبولوجية نظيفة ومفتوحة (`retopo_poles`):** أقطاب **Valence-3** (في حديقة الوادي والمطل والغرب والطاقة الشمسية) + أقطاب **Valence-5** (عند السرج والجرف الشمالي) لتوجيه الصفوف بدون أي تكسّر
- **69** ضلع حافة متصل للمسارات الثلاثة حسب الأعمار مفحوصة كل **5 متر** (`873` نقطة في `trail_grade_samples_5m`)
- **85** وصلة انحدار عمودية خطرة (`≥ 45%`) تم حذفها وإغلاقها لحماية التربة والسلامة (`removed_steep_link`)
- **47** جدار استنادي حجري جاف ثلاثي الأبعاد (`Muretti a Secco / Dana RSCN`) + **76** حوض تصريف مياه (`IMBA Rolling Grade Dips`) + مقاطع **A–A, B–B, C–C** (`retopo_sections`)
- ملف شبكة ثلاثية الأبعاد جاهز لبرنامج **Blender**: `04_zone03_ecoadventure/Zone03_Retopology_Mesh_3D.obj`

---

## هيكل المجلدات والملفات (كيف يعمل الربط التلقائي)

```text
fuheis-master-qgis/
│
├── Fuheis_Master_AllZones.qgz        ← ⭐ الملف الرئيسي (يقرأ تلقائياً من الزونات الثلاثة + الداتا المشتركة!)
│
├── 01_base_data/                     ← 📂 الداتا المشتركة للقراءة فقط (DEM 3D, Hillshade, OSM, Topography, Vegetation, Cadastre 2025)
│
├── 02_zone01_wadea/                  ← 🟠 زون 1 (وديع — Hill A / القناطر)
│   ├── Zone01_Wadea.qgz                 (افتح هذا الملف للتعديل على زون 1)
│   └── Zone01_Wadea.gpkg                (ملف تعديلات زون 1 — مربوط بالملف الرئيسي!)
│
├── 03_zone02_mohammed/               ← 🟢 زون 2 (محمد — مصاطب وادي أبو طارة)
│   ├── Zone02_Mohammed.qgz              (افتح هذا الملف للتعديل على زون 2)
│   ├── Zone02_Mohammed_work.gpkg        (ملف تعديلات زون 2 — مربوط بالملف الرئيسي!)
│   └── Zone02_Mohammed_review.gpkg
│
├── 04_zone03_ecoadventure/           ← 🔵 زون 3 (Urban Retopology + المسارات الثلاثة + الجلسات + حديقة الوادي + خريطة الميول)
│   ├── Zone03_EcoAdventure.qgz          (افتح هذا الملف للتعديل على زون 3)
│   ├── Zone03_design.gpkg               (ملف تعديلات زون 3 — يضم شبكة الري توبولوجي والجدران والمسارات!)
│   ├── Zone03_Retopology_Mesh_3D.obj    (شبكة رباعية ثلاثية الأبعاد قابلة للتعديل في Blender)
│   ├── Zone03_analysis.gpkg
│   └── rasters/                         (خريطة الميول الحرارية 3 فئات + راسترات التحليل 5م)
│
├── 05_ibrahim_hillside_v6/           ← 🟣 إبراهيم (Hillside Plan v6 / القناطر — مربوط تلقائياً بالملف الرئيسي!)
│   ├── Ibrahim_Fuheis_v6.qgz            (افتح هذا الملف للتعديل على مخطط إبراهيم)
│   └── Ibrahim_Fuheis_v6.gpkg           (398 مبنى 3D + 270 قطعة + 89 شارع + 6 جسور قناطر + 71 واجهة غابة!)
│
└── exports/
    ├── Zone03_Urban_Retopology_Process.png
    └── Zone03_Slope_HeatMap_3Categories.png
```

---

## طريقة العمل الجماعي (أنت وأصدقاؤك)

1. **تحميل المشروع كامل** (Clone عبر GitHub Desktop أو Pull origin للحصول على آخر تحديث).
2. **كل شخص يفتح ملف زونه فقط ويعدّل على الـ `.gpkg` الخاص بزونه:**
   - صاحب **زون 1** يفتح `02_zone01_wadea/Zone01_Wadea.qgz` ويعدّل `Zone01_Wadea.gpkg`.
   - صاحب **زون 2** يفتح `03_zone02_mohammed/Zone02_Mohammed.qgz` ويعدّل `Zone02_Mohammed_work.gpkg`.
   - صاحب **زون 3** يفتح `04_zone03_ecoadventure/Zone03_EcoAdventure.qgz` ويعدّل `Zone03_design.gpkg`.
   - ⚠️ **لا تعدّل ملفات `01_base_data/` ولا تعدّل زون زميلك** حتى لا يحصل تعارض (Conflict) عند الرفع!
3. **ارفع ملف الـ `.gpkg` المعدّل إلى GitHub** (Commit & Push في GitHub Desktop).
4. **افتح الملف الرئيسي `Fuheis_Master_AllZones.qgz`**:
   - سيقرأ تلقائياً آخر تعديلات الزونات الثلاثة مجتمعة فوق داتا الفحيص المشتركة!
   - لمشاهدة المشروع بالكامل **3D**: اختر **`View → 3D Map Views → New 3D Map View`**.

---

![Zone 03 Topographic Slope Heat Map](exports/Zone03_Slope_HeatMap_3Categories.png)
