# Fuheis Master QGIS Workspace — All 3 Zones (Live-Linked 2D + 3D)
**المشروع الجماعي الموحّد للفحيص — الأردن (`EPSG:32636`)**

بنية عمل جماعي احترافية على **GitHub** بحيث يكون لكل عضو زون وملف تعديلات مستقل، **وأي تعديل يحفظه أي زميل في ملف زونه يظهر تلقائياً في الملف الرئيسي `Fuheis_Master_AllZones.qgz` بدون أي نسخ يدوي أو تعارضات!**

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
├── 04_zone03_ecoadventure/           ← 🔵 زون 3 (Eco-Adventure District + المسارات الثلاثة + الجلسات + حديقة الوادي + خريطة الميول)
│   ├── Zone03_EcoAdventure.qgz          (افتح هذا الملف للتعديل على زون 3)
│   ├── Zone03_design.gpkg               (ملف تعديلات زون 3 — مربوط بالملف الرئيسي!)
│   ├── Zone03_analysis.gpkg
│   └── rasters/                         (خريطة الميول الحرارية 3 فئات + راسترات التحليل 5م)
│
└── exports/
    └── Zone03_Slope_HeatMap_3Categories.png
```

---

## طريقة العمل الجماعي (أنت وأصدقاؤك)

1. **تحميل المشروع كامل** (Clone عبر GitHub Desktop / Git أو Download ZIP وفك الضغط في مجلد واحد بدون تغيير أسماء المجلدات).
2. **كل شخص يفتح ملف زونه فقط ويعدّل على الـ `.gpkg` الخاص بزونه:**
   - صاحب **زون 1** يفتح `02_zone01_wadea/Zone01_Wadea.qgz` ويعدّل `Zone01_Wadea.gpkg`.
   - صاحب **زون 2** يفتح `03_zone02_mohammed/Zone02_Mohammed.qgz` ويعدّل `Zone02_Mohammed_work.gpkg`.
   - صاحب **زون 3** يفتح `04_zone03_ecoadventure/Zone03_EcoAdventure.qgz` ويعدّل `Zone03_design.gpkg`.
   - ⚠️ **لا تعدّل ملفات `01_base_data/` ولا تعدّل زون زميلك** حتى لا يحصل تعارض (Conflict) عند الرفع!
3. **ارفع ملف الـ `.gpkg` المعدّل إلى GitHub** (Commit & Push في GitHub Desktop أو Upload في نفس مجلد الزون).
4. **افتح الملف الرئيسي `Fuheis_Master_AllZones.qgz`**:
   - سيقرأ تلقائياً آخر تعديلات الزونات الثلاثة مجتمعة فوق داتا الفحيص المشتركة!
   - لمشاهدة المشروع بالكامل **3D**: اختر **`View → 3D Map Views → New 3D Map View`**.

---

![Zone 03 Topographic Slope Heat Map](exports/Zone03_Slope_HeatMap_3Categories.png)
