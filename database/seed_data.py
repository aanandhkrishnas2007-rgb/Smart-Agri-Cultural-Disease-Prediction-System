"""Complete agricultural disease catalog for all 21 PlantVillage classes (Stage 9).

Covers Corn (4), Grape (4), Potato (3), and Tomato (10) using verified symptoms,
causes, preventive practices, and safe non-dosage management recommendations from
reliable university extension and agricultural plant pathology references.
"""

from typing import Dict, List, Tuple

REFERENCE_CROPS: List[Tuple[str, str]] = [
    ("Tomato", "Solanum lycopersicum — warm-season vegetable crop susceptible to fungal, bacterial, viral, and mite disorders."),
    ("Potato", "Solanum tuberosum — tuber crop commonly affected by early and late foliar blights."),
    ("Grape", "Vitis vinifera — perennial vine crop vulnerable to fungal rots, trunk diseases, and leaf blights."),
    ("Corn", "Zea mays — cereal crop (maize) susceptible to rusts and foliar blights."),
]

SAFETY_NOTE_STANDARD = (
    "General agricultural guidance from extension references. Consult a certified local "
    "agricultural extension officer before using any crop protection product; no unsupported pesticide dosages are prescribed."
)

DISEASE_CATALOG: List[Dict[str, object]] = [
    # --- CORN (4 classes) ---
    {
        "crop_name": "Corn",
        "class_label": "Corn___Cercospora_leaf_spot Gray_leaf_spot",
        "disease_name": "Corn Gray Leaf Spot",
        "is_healthy": 0,
        "symptoms": (
            "Small tan spots on lower leaves that elongate into rectangular, matchstick-shaped gray-to-tan lesions "
            "strictly bounded by parallel leaf veins."
        ),
        "causes": "Caused by the fungus Cercospora zeae-maydis, overwintering in corn residue and thriving in warm, humid, overcast weather.",
        "reference_source": "Purdue Extension & Crop Protection Network (Corn Disease Management)",
        "prevention": "Plant resistant corn hybrids, rotate away from continuous corn, and manage heavy surface crop residue where erosion permits.",
        "management_recommendations": (
            "Scout lower leaves prior to tasseling, avoid prolonged overhead irrigation at dusk, and consult local "
            "extension thresholds if lesions reach ear leaves."
        ),
        "safety_note": SAFETY_NOTE_STANDARD,
    },
    {
        "crop_name": "Corn",
        "class_label": "Corn___Common_rust",
        "disease_name": "Corn Common Rust",
        "is_healthy": 0,
        "symptoms": (
            "Small, oval-to-elongated cinnamon-brown pustules scattered across both upper and lower leaf surfaces "
            "that rupture the epidermis and release powdery rust spores."
        ),
        "causes": "Caused by the fungus Puccinia sorghi; windborne spores arrive from warmer regions during cool-to-moderate temperatures and high humidity.",
        "reference_source": "University of Illinois & Purdue Extension Field Crop Pathology",
        "prevention": "Select locally adapted rust-tolerant corn hybrids and plant within recommended regional planting windows.",
        "management_recommendations": (
            "Monitor upper canopy foliage during vegetative stages; most adapted field corn hybrids tolerate mild infections without intervention."
        ),
        "safety_note": SAFETY_NOTE_STANDARD,
    },
    {
        "crop_name": "Corn",
        "class_label": "Corn___Northern_Leaf_Blight",
        "disease_name": "Corn Northern Leaf Blight",
        "is_healthy": 0,
        "symptoms": (
            "Long, elliptical or cigar-shaped grayish-green to tan lesions (2.5–15 cm) developing first on lower leaves "
            "and progressing upward under favorable humidity."
        ),
        "causes": "Caused by the fungus Exserohilum turcicum, overwintering on infested corn debris and spreading via wind and rain splash.",
        "reference_source": "Cornell Field Crops & Penn State Extension",
        "prevention": "Use hybrids with partial or race-specific resistance, rotate with non-host crops (such as legumes), and incorporate or manage infected residue.",
        "management_recommendations": (
            "Inspect fields before silking to track lesion progression toward the ear leaf and seek regional extension guidance if disease pressure is severe."
        ),
        "safety_note": SAFETY_NOTE_STANDARD,
    },
    {
        "crop_name": "Corn",
        "class_label": "Corn___healthy",
        "disease_name": "Healthy Corn Leaf",
        "is_healthy": 1,
        "symptoms": "Uniform green leaf blade with intact margins and no necrotic lesions, pustules, or chlorotic streaking.",
        "causes": "No foliar pathogen symptoms detected on the inspected leaf image.",
        "reference_source": "USDA / Extension Agronomic Monitoring Guidelines",
        "prevention": "Maintain balanced soil fertility, proper plant spacing, weed control, and crop rotation.",
        "management_recommendations": (
            "Continue routine weekly field scouting, monitor soil moisture, and inspect lower leaves after humid weather."
        ),
        "safety_note": "Healthy leaf detected; no disease intervention required.",
    },
    # --- GRAPE (4 classes) ---
    {
        "crop_name": "Grape",
        "class_label": "Grape___Black_rot",
        "disease_name": "Grape Black Rot",
        "is_healthy": 0,
        "symptoms": (
            "Small reddish-brown circular spots on upper leaf surfaces that enlarge with dark brown borders "
            "and tiny black fruiting bodies (pycnidia) arranged in a ring inside the lesion."
        ),
        "causes": "Caused by the fungus Guignardia bidwellii, overwintering in mummified berries and infected canes and spreading during warm spring rains.",
        "reference_source": "Cornell Viticulture & Ohio State University Extension",
        "prevention": "Remove mummified fruit and infected canes during dormant pruning, prune for open canopy airflow, and control weeds beneath vines.",
        "management_recommendations": (
            "Sanitize vineyard rows, monitor young shoots closely from bud break through early fruit set, and follow regional viticulture advisories."
        ),
        "safety_note": SAFETY_NOTE_STANDARD,
    },
    {
        "crop_name": "Grape",
        "class_label": "Grape___Esca_(Black_Measles)",
        "disease_name": "Grape Esca (Black Measles)",
        "is_healthy": 0,
        "symptoms": (
            "Distinctive interveinal 'tiger-stripe' yellowing or reddish discoloration on leaves bordered by green veins, "
            "often accompanied by premature leaf drying and dark spotting on berries."
        ),
        "causes": "Complex of wood-colonizing fungi (including Phaeomoniella chlamydospora and Phaeoacremonium spp.) entering through pruning wounds.",
        "reference_source": "UC IPM (University of California Agriculture & Natural Resources)",
        "prevention": "Prune during dry weather to minimize spore infection of fresh wounds, disinfect pruning tools, and avoid large unnecessary pruning cuts.",
        "management_recommendations": (
            "Mark symptomatic vines for observation, remove dead cordons/wood cleanly below discolored vascular tissue, and burn or dispose of infected prunings."
        ),
        "safety_note": SAFETY_NOTE_STANDARD,
    },
    {
        "crop_name": "Grape",
        "class_label": "Grape___Leaf_blight_(Isariopsis_Leaf_Spot)",
        "disease_name": "Grape Leaf Blight (Isariopsis Leaf Spot)",
        "is_healthy": 0,
        "symptoms": (
            "Irregular dark brown-to-reddish lesions on leaves that coalesce into large necrotic patches, "
            "leading to early defoliation late in the season."
        ),
        "causes": "Caused by the fungus Pseudocercospora vitis (formerly Isariopsis clavispora), favored by warm, humid conditions and dense foliage.",
        "reference_source": "ICAR / Viticulture Plant Pathology Extension Reference",
        "prevention": "Maintain balanced vine vigor, train and prune canopies for good air circulation, and clear fallen infected leaves after harvest.",
        "management_recommendations": (
            "Avoid overhead wetting late in the day, remove severely blighted lower leaves when practical, and consult a local horticulture specialist."
        ),
        "safety_note": SAFETY_NOTE_STANDARD,
    },
    {
        "crop_name": "Grape",
        "class_label": "Grape___healthy",
        "disease_name": "Healthy Grape Leaf",
        "is_healthy": 1,
        "symptoms": "Vibrant, evenly green grapevine leaf with clean serrations and no spots, tiger-striping, or blight.",
        "causes": "No foliar disease indicators detected on the submitted leaf.",
        "reference_source": "UC IPM Vineyard Management Guidelines",
        "prevention": "Practice seasonal canopy management, drip irrigation, and clean winter pruning.",
        "management_recommendations": (
            "Continue regular vineyard scouting, especially before and after spring rainfall events."
        ),
        "safety_note": "Healthy leaf detected; no disease intervention required.",
    },
    # --- POTATO (3 classes) ---
    {
        "crop_name": "Potato",
        "class_label": "Potato___Early_blight",
        "disease_name": "Potato Early Blight",
        "is_healthy": 0,
        "symptoms": (
            "Dark brown-to-black circular lesions with concentric target-board rings on older lower leaves, "
            "frequently bordered by yellowing tissue."
        ),
        "causes": "Caused by the fungus Alternaria solani, encouraged by warm temperatures, heavy dew, and nutrient or moisture stress.",
        "reference_source": "CIP (International Potato Center) & NDSU Extension",
        "prevention": "Rotate potatoes with non-solanaceous crops for 2–3 years, plant certified seed tubers, and maintain steady nitrogen and potassium nutrition.",
        "management_recommendations": (
            "Irrigate early in the day so foliage dries quickly, eliminate volunteer solanaceous weeds, and consult local extension guidelines for threshold action."
        ),
        "safety_note": SAFETY_NOTE_STANDARD,
    },
    {
        "crop_name": "Potato",
        "class_label": "Potato___Late_blight",
        "disease_name": "Potato Late Blight",
        "is_healthy": 0,
        "symptoms": (
            "Water-soaked pale-to-dark green blotches on leaf tips or margins that rapidly turn brown-black, "
            "often showing white cottony spore growth on leaf undersides in cool, humid weather."
        ),
        "causes": "Caused by the oomycete Phytophthora infestans, spreading rapidly during cool, wet, cloudy, or foggy periods.",
        "reference_source": "CIP & Cornell Vegetable MD Online",
        "prevention": "Plant certified disease-free seed tubers, destroy cull piles and volunteer potatoes, and hill soil well over tubers.",
        "management_recommendations": (
            "Scout fields frequently during cool humid weather, remove isolated infected plants promptly into sealed bags, "
            "and contact a local agronomist immediately because late blight spreads rapidly."
        ),
        "safety_note": SAFETY_NOTE_STANDARD,
    },
    {
        "crop_name": "Potato",
        "class_label": "Potato___healthy",
        "disease_name": "Healthy Potato Leaf",
        "is_healthy": 1,
        "symptoms": "Clean green compound leaflets free from water-soaked lesions, concentric rings, or chlorosis.",
        "causes": "No foliar disease symptoms observed.",
        "reference_source": "CIP Crop Health Monitoring Reference",
        "prevention": "Use certified seed tubers, balanced fertilization, proper hilling, and clean crop rotation.",
        "management_recommendations": (
            "Continue routine monitoring during flowering and cool, damp weather."
        ),
        "safety_note": "Healthy leaf detected; no disease intervention required.",
    },
    # --- TOMATO (10 classes) ---
    {
        "crop_name": "Tomato",
        "class_label": "Tomato___Bacterial_spot",
        "disease_name": "Tomato Bacterial Spot",
        "is_healthy": 0,
        "symptoms": (
            "Small, water-soaked dark brown-to-black greasy spots on leaves (often with faint yellow halos) "
            "that may coalesce, causing leaf yellowing and drop."
        ),
        "causes": "Caused by Xanthomonas bacteria (e.g., X. euvesicatoria, X. perforans), spread via contaminated seed, transplants, rain splash, and handling wet plants.",
        "reference_source": "University of Florida IFAS & Cornell Vegetable MD Online",
        "prevention": "Use certified pathogen-free seed and healthy transplants, avoid overhead irrigation, and rotate away from tomatoes and peppers for 2–3 years.",
        "management_recommendations": (
            "Do not prune, tie, or harvest when foliage is wet; sanitize stakes/tools and remove severely infected lower foliage."
        ),
        "safety_note": SAFETY_NOTE_STANDARD,
    },
    {
        "crop_name": "Tomato",
        "class_label": "Tomato___Early_blight",
        "disease_name": "Tomato Early Blight",
        "is_healthy": 0,
        "symptoms": (
            "Dark brown circular spots with concentric target-like rings on older lower leaves, "
            "surrounded by yellow halos that progress upward and cause defoliation."
        ),
        "causes": "Caused by the fungus Alternaria solani (and A. tomatophila), overwintering on crop debris and favored by warm, humid conditions.",
        "reference_source": "Cornell Vegetable MD Online & Clemson Cooperative Extension",
        "prevention": "Practice 2–3 year crop rotation, mulch soil to block soil splash, stake plants, and space for airflow.",
        "management_recommendations": (
            "Prune off infected lower leaves carefully, water at the soil line rather than overhead, and clear plant debris at season end."
        ),
        "safety_note": SAFETY_NOTE_STANDARD,
    },
    {
        "crop_name": "Tomato",
        "class_label": "Tomato___Late_blight",
        "disease_name": "Tomato Late Blight",
        "is_healthy": 0,
        "symptoms": (
            "Large, irregular greenish-black water-soaked lesions on leaves and stems that turn brown and papery, "
            "with white downy growth visible underneath during cool, damp weather."
        ),
        "causes": "Caused by the oomycete Phytophthora infestans, spread rapidly by windborne spores in cool, wet, high-humidity environments.",
        "reference_source": "USAblight / Cornell Vegetable MD Online",
        "prevention": "Inspect transplants carefully before planting, space plants widely for fast leaf drying, and avoid evening overhead watering.",
        "management_recommendations": (
            "Remove and bag severely infected plants immediately to limit airborne spread (do not compost) and consult local extension alerts."
        ),
        "safety_note": SAFETY_NOTE_STANDARD,
    },
    {
        "crop_name": "Tomato",
        "class_label": "Tomato___Leaf_Mold",
        "disease_name": "Tomato Leaf Mold",
        "is_healthy": 0,
        "symptoms": (
            "Pale green-to-yellow spots on the upper leaf surface paired with velvety olive-green to grayish-purple "
            "mold growth on the corresponding underside."
        ),
        "causes": "Caused by the fungus Passalora fulva (formerly Fulvia fulva), common in greenhouses, polyhouses, and high-humidity (>85%) canopies.",
        "reference_source": "University of Minnesota Extension & UC IPM",
        "prevention": "Grow leaf-mold-resistant tomato cultivars, increase greenhouse/tunnel ventilation, and keep relative humidity below 85%.",
        "management_recommendations": (
            "Prune lower leaves and suckers to boost airflow, water early in the morning at the root zone, and sanitize greenhouse structures between crops."
        ),
        "safety_note": SAFETY_NOTE_STANDARD,
    },
    {
        "crop_name": "Tomato",
        "class_label": "Tomato___Septoria_leaf_spot",
        "disease_name": "Tomato Septoria Leaf Spot",
        "is_healthy": 0,
        "symptoms": (
            "Numerous small circular spots (2–3 mm) with dark brown margins and tan-to-gray centers dotted with tiny black pycnidia, "
            "starting on the oldest lower leaves."
        ),
        "causes": "Caused by the fungus Septoria lycopersici, overwintering on tomato debris and solanaceous weeds and splashing upward during rain or watering.",
        "reference_source": "Missouri Botanical Garden & Wisconsin Horticulture Extension",
        "prevention": "Mulch around plant bases, stake or cage plants off the ground, remove nightshade weeds, and rotate crops.",
        "management_recommendations": (
            "Strip infected lower leaves using clean tools, switch to drip or base watering, and dispose of crop residue after harvest."
        ),
        "safety_note": SAFETY_NOTE_STANDARD,
    },
    {
        "crop_name": "Tomato",
        "class_label": "Tomato___Spider_mites Two-spotted_spider_mite",
        "disease_name": "Tomato Two-Spotted Spider Mite Damage",
        "is_healthy": 0,
        "symptoms": (
            "Fine pale-yellow stippling (pinprick speckles) on upper leaf surfaces that turns bronze or silvery; "
            "fine webbing and tiny mites may be visible on leaf undersides."
        ),
        "causes": "Caused by feeding of the two-spotted spider mite (Tetranychus urticae), flourishing in hot, dry, dusty conditions.",
        "reference_source": "UC IPM Tomato Pest Management Guidelines",
        "prevention": "Keep plants well hydrated to avoid drought stress, reduce field dust, and preserve natural predatory mites and beneficial insects.",
        "management_recommendations": (
            "Inspect leaf undersides with a hand lens, prune heavily infested leaves, and rinse foliage gently with water or consult local IPM advisors."
        ),
        "safety_note": SAFETY_NOTE_STANDARD,
    },
    {
        "crop_name": "Tomato",
        "class_label": "Tomato___Target_Spot",
        "disease_name": "Tomato Target Spot",
        "is_healthy": 0,
        "symptoms": (
            "Small pinpoint water-soaked spots that expand into brown circular lesions with subtle concentric rings "
            "and yellow halos, often causing lower leaf drop."
        ),
        "causes": "Caused by the fungus Corynespora cassiicola, thriving in warm, humid climates with extended leaf wetness.",
        "reference_source": "University of Florida IFAS Extension",
        "prevention": "Improve air movement via proper plant spacing and pruning, avoid overhead irrigation, and rotate away from host crops.",
        "management_recommendations": (
            "Remove heavily affected lower leaves, sanitize trellises/stakes after harvest, and seek local extension recommendations if spreading rapidly."
        ),
        "safety_note": SAFETY_NOTE_STANDARD,
    },
    {
        "crop_name": "Tomato",
        "class_label": "Tomato___Tomato_Yellow_Leaf_Curl_Virus",
        "disease_name": "Tomato Yellow Leaf Curl Virus (TYLCV)",
        "is_healthy": 0,
        "symptoms": (
            "Upward cupping/curling of leaf margins, pronounced yellowing between veins, reduced leaf size, "
            "and stunted bushy shoot growth with flower drop."
        ),
        "causes": "Viral disease transmitted persistently by the silverleaf whitefly (Bemisia tabaci), not by casual plant-to-plant touch.",
        "reference_source": "UC IPM & FAO / AVRDC Tomato Disease Guide",
        "prevention": "Plant TYLCV-tolerant/resistant varieties, use insect-proof netting in nurseries, control weeds, and use reflective mulches.",
        "management_recommendations": (
            "Monitor whitefly populations with yellow sticky traps, rogue out early-infected young plants to protect neighbors, and manage whiteflies via local IPM."
        ),
        "safety_note": SAFETY_NOTE_STANDARD,
    },
    {
        "crop_name": "Tomato",
        "class_label": "Tomato___Tomato_mosaic_virus",
        "disease_name": "Tomato Mosaic Virus (ToMV)",
        "is_healthy": 0,
        "symptoms": (
            "Light- and dark-green mottled mosaic patterns across leaves, occasional fern-like narrowing of leaflets, "
            "and mild-to-moderate plant stunting."
        ),
        "causes": "Caused by Tomato mosaic virus, a highly stable virus spread mechanically via contaminated hands, tools, seed coats, and tobacco products.",
        "reference_source": "Cornell Vegetable MD Online & Penn State Extension",
        "prevention": "Use certified virus-free or resistant seed, wash hands thoroughly with soap before handling plants, and disinfect tools regularly.",
        "management_recommendations": (
            "Remove symptomatic plants carefully without brushing healthy foliage, do not use tobacco near tomatoes, and rotate out of infected soil debris."
        ),
        "safety_note": SAFETY_NOTE_STANDARD,
    },
    {
        "crop_name": "Tomato",
        "class_label": "Tomato___healthy",
        "disease_name": "Healthy Tomato Leaf",
        "is_healthy": 1,
        "symptoms": "Uniform deep-green leaflets with normal shape and no spotting, curling, mosaic mottling, or stippling.",
        "causes": "No disease or pest damage indicators detected on the inspected leaf.",
        "reference_source": "Cornell & UC IPM Healthy Crop Monitoring Guide",
        "prevention": "Maintain steady root-zone watering, mulching, trellising, and clean garden sanitation.",
        "management_recommendations": (
            "Continue weekly inspections of lower and upper leaves, especially during warm or humid weather."
        ),
        "safety_note": "Healthy leaf detected; no disease intervention required.",
    },
]
