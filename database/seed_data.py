"""
Product Catalog seed data.

Run via: python scripts/init_db.py
Generates: 17 brands, 8 suppliers, 5 warehouses, 14 categories,
           123 products, 30 customers, 300 orders, ~600 order items,
           400 reviews, inventory records, and pricing history.
"""
from __future__ import annotations

import logging
import random
from datetime import date, datetime, timedelta

from database.connection import get_connection

logger = logging.getLogger(__name__)
random.seed(42)


# ── Reference Data ──────────────────────────────────────────────────────────

CATEGORIES = [
    # (name, slug, parent_slug, description)
    ("Electronics",           "electronics",          None,            "Consumer electronics and gadgets"),
    ("Smartphones",           "smartphones",          "electronics",   "Mobile phones and accessories"),
    ("Laptops & Computers",   "laptops",              "electronics",   "Notebooks, desktops, and peripherals"),
    ("Audio & Headphones",    "audio",                "electronics",   "Headphones, earbuds, and speakers"),
    ("Cameras & Photography", "cameras",              "electronics",   "Digital cameras and lenses"),
    ("Clothing & Apparel",    "clothing",             None,            "Fashion, footwear, and accessories"),
    ("Men's Clothing",        "mens-clothing",        "clothing",      "Clothing and shoes for men"),
    ("Women's Clothing",      "womens-clothing",      "clothing",      "Clothing and shoes for women"),
    ("Home & Kitchen",        "home-kitchen",         None,            "Furniture, appliances, and décor"),
    ("Kitchen Appliances",    "kitchen-appliances",   "home-kitchen",  "Small and large kitchen appliances"),
    ("Furniture & Décor",     "furniture",            "home-kitchen",  "Furniture and interior design"),
    ("Sports & Outdoors",     "sports",               None,            "Sporting goods and outdoor gear"),
    ("Beauty & Personal Care","beauty",               None,            "Skincare, haircare, and grooming"),
    ("Books & Media",         "books",                None,            "Books, e-books, and learning resources"),
]

BRANDS = [
    # (name, country, website, founded_year, tier)
    ("Apple",               "USA",         "https://apple.com",       1976, "premium"),
    ("Samsung",             "South Korea", "https://samsung.com",     1969, "mid-range"),
    ("Sony",                "Japan",       "https://sony.com",        1946, "premium"),
    ("Nike",                "USA",         "https://nike.com",        1964, "premium"),
    ("Adidas",              "Germany",     "https://adidas.com",      1949, "mid-range"),
    ("IKEA",                "Sweden",      "https://ikea.com",        1943, "budget"),
    ("Philips",             "Netherlands", "https://philips.com",     1891, "mid-range"),
    ("LG Electronics",      "South Korea", "https://lg.com",          1958, "mid-range"),
    ("Dell Technologies",   "USA",         "https://dell.com",        1984, "mid-range"),
    ("HP Inc",              "USA",         "https://hp.com",          1939, "mid-range"),
    ("Dyson",               "UK",          "https://dyson.com",       1991, "premium"),
    ("L'Oreal",             "France",      "https://loreal.com",      1909, "mid-range"),
    ("Levi's",              "USA",         "https://levi.com",        1853, "mid-range"),
    ("Canon",               "Japan",       "https://canon.com",       1937, "mid-range"),
    ("Bose",                "USA",         "https://bose.com",        1964, "premium"),
    ("Penguin Random House","USA",         "https://penguinrandomhouse.com", 1935, "budget"),
    ("O'Reilly Media",      "USA",         "https://oreilly.com",     1978, "mid-range"),
]

SUPPLIERS = [
    # (name, email, country, lead_time_days, reliability_score)
    ("TechSource Global",       "orders@techsource.cn",     "China",      14, 0.92),
    ("EuroDistrib GmbH",        "supply@eurodistrib.de",    "Germany",     7, 0.95),
    ("AsiaManufacturing Co",    "sales@asiamfg.vn",         "Vietnam",    21, 0.87),
    ("NorthAm Wholesale",       "ops@namwholesale.com",     "USA",         5, 0.98),
    ("Textile Partners Ltd",    "orders@textilep.bd",       "Bangladesh", 28, 0.83),
    ("Home Goods Direct",       "supply@homegoodsdirect.pl","Poland",     10, 0.90),
    ("Beauty Supply Chain",     "orders@beautysupply.fr",   "France",     12, 0.94),
    ("Media Distributors Inc",  "media@mdistrib.co.uk",     "UK",          3, 0.99),
]

WAREHOUSES = [
    # (name, city, country, capacity)
    ("West Coast Hub",          "Los Angeles",  "USA",         50000),
    ("East Coast Hub",          "New York",     "USA",         45000),
    ("European Distribution",   "Amsterdam",    "Netherlands", 40000),
    ("Asia Pacific Center",     "Singapore",    "Singapore",   35000),
    ("UK Fulfillment",          "London",       "UK",          30000),
]

# ── Products ────────────────────────────────────────────────────────────────

PRODUCTS = [
    # (sku, name, description, category_slug, brand_name, supplier_name,
    #  base_price, cost_price, weight_kg, is_featured, launch_date)

    # ── Smartphones ──────────────────────────────────────────────────────────
    ("APL-IP15PM-256BLK", "Apple iPhone 15 Pro Max 256GB Black Titanium",
     "The most advanced iPhone with A17 Pro chip, 48MP main camera, titanium design.",
     "smartphones", "Apple", "TechSource Global", 1199.00, 780.00, 0.221, 1, "2023-09-22"),

    ("APL-IP15P-128BLK",  "Apple iPhone 15 Pro 128GB Black Titanium",
     "Pro-grade performance in a compact 6.1\" titanium body. A17 Pro chip.",
     "smartphones", "Apple", "TechSource Global", 999.00, 640.00, 0.187, 1, "2023-09-22"),

    ("APL-IP15-256BLU",   "Apple iPhone 15 256GB Blue",
     "Dynamic Island, A16 Bionic chip, 48MP camera. Blue colorway.",
     "smartphones", "Apple", "TechSource Global", 829.00, 530.00, 0.171, 0, "2023-09-22"),

    ("APL-IP15-128PNK",   "Apple iPhone 15 128GB Pink",
     "Dynamic Island, A16 Bionic chip, 48MP camera. Pink colorway.",
     "smartphones", "Apple", "TechSource Global", 799.00, 510.00, 0.171, 0, "2023-09-22"),

    ("APL-IPSE3-64BLK",   "Apple iPhone SE 3rd Gen 64GB Midnight",
     "Affordable iPhone with A15 Bionic chip and Touch ID. 4.7\" display.",
     "smartphones", "Apple", "TechSource Global", 429.00, 270.00, 0.144, 0, "2022-03-18"),

    ("SAM-S24U-256GRY",   "Samsung Galaxy S24 Ultra 256GB Titanium Gray",
     "Ultimate Android flagship: 200MP camera, built-in S Pen, 6.8\" display.",
     "smartphones", "Samsung", "TechSource Global", 1299.00, 820.00, 0.232, 1, "2024-01-17"),

    ("SAM-S24P-256BLK",   "Samsung Galaxy S24+ 256GB Marble Gray",
     "Large 6.7\" AMOLED display, Snapdragon 8 Gen 3, triple camera system.",
     "smartphones", "Samsung", "TechSource Global", 999.00, 620.00, 0.196, 0, "2024-01-17"),

    ("SAM-S24-128BLK",    "Samsung Galaxy S24 128GB Onyx Black",
     "Compact Android powerhouse with 6.2\" display and AI-enhanced camera.",
     "smartphones", "Samsung", "TechSource Global", 799.00, 490.00, 0.167, 1, "2024-01-17"),

    ("SAM-A54-256BLU",    "Samsung Galaxy A54 5G 256GB Awesome Blue",
     "Mid-range 5G with 6.4\" Super AMOLED display and 50MP camera.",
     "smartphones", "Samsung", "TechSource Global", 449.00, 270.00, 0.202, 0, "2023-03-24"),

    ("SAM-A34-128PRP",    "Samsung Galaxy A34 5G 128GB Awesome Violet",
     "5G connectivity, 48MP camera, 5000mAh battery at a great price.",
     "smartphones", "Samsung", "TechSource Global", 349.00, 205.00, 0.199, 0, "2023-03-24"),

    ("SAM-A14-128BLK",    "Samsung Galaxy A14 128GB Black",
     "Entry-level Samsung with 6.6\" display and 50MP camera system.",
     "smartphones", "Samsung", "TechSource Global", 199.00, 115.00, 0.201, 0, "2023-01-25"),

    ("SAM-ZF5-512BLK",    "Samsung Galaxy Z Fold 5 512GB Phantom Black",
     "Flagship foldable with 7.6\" inner display and 6.2\" cover display.",
     "smartphones", "Samsung", "TechSource Global", 1799.00, 1150.00, 0.253, 1, "2023-07-26"),

    ("SAM-ZFL5-256CRM",   "Samsung Galaxy Z Flip 5 256GB Cream",
     "Compact flip-style foldable. 3.4\" cover display, Snapdragon 8 Gen 2.",
     "smartphones", "Samsung", "TechSource Global", 999.00, 620.00, 0.187, 0, "2023-07-26"),

    ("SNY-X1V-256BLK",    "Sony Xperia 1 V 256GB Black",
     "Cinema-grade mobile with 4K OLED display and triple camera co-developed with Alpha.",
     "smartphones", "Sony", "TechSource Global", 1399.00, 890.00, 0.187, 0, "2023-05-24"),

    ("SNY-X5IV-128BLK",   "Sony Xperia 5 IV 128GB Black",
     "Compact flagship with 6.1\" FHD+ OLED, 3.5mm headphone jack, 5000mAh battery.",
     "smartphones", "Sony", "TechSource Global", 849.00, 530.00, 0.172, 0, "2022-10-27"),

    # ── Laptops & Computers ───────────────────────────────────────────────────
    ("APL-MBP14-M3P-18",  "Apple MacBook Pro 14\" M3 Pro 18GB/512GB Space Black",
     "Professional laptop with M3 Pro chip, Liquid Retina XDR display, 18 hours battery.",
     "laptops", "Apple", "TechSource Global", 1999.00, 1280.00, 1.610, 1, "2023-11-07"),

    ("APL-MBP16-M3MX-36", "Apple MacBook Pro 16\" M3 Max 36GB/1TB Space Black",
     "Ultimate pro workstation: M3 Max chip, 40-core GPU, 16\" Liquid Retina XDR.",
     "laptops", "Apple", "TechSource Global", 3499.00, 2250.00, 2.140, 1, "2023-11-07"),

    ("APL-MBA-M2-8-256",  "Apple MacBook Air 13\" M2 8GB/256GB Midnight",
     "Fanless, all-day battery, M2 chip. The world's most popular laptop.",
     "laptops", "Apple", "TechSource Global", 1099.00, 700.00, 1.240, 0, "2022-06-24"),

    ("APL-MBA-M2-16-512", "Apple MacBook Air 13\" M2 16GB/512GB Starlight",
     "M2 chip with 16GB unified memory. Great for demanding workflows.",
     "laptops", "Apple", "TechSource Global", 1499.00, 960.00, 1.240, 0, "2022-06-24"),

    ("DEL-XPS15-I7-32",   "Dell XPS 15 Intel i7 32GB/1TB OLED",
     "Premium Windows laptop: 3.5K OLED touch display, i7-13700H, RTX 4060.",
     "laptops", "Dell Technologies", "NorthAm Wholesale", 1799.00, 1150.00, 1.860, 1, "2023-04-11"),

    ("DEL-XPS13-I5-16",   "Dell XPS 13 Intel i5 16GB/512GB",
     "Ultra-portable 13.4\" InfinityEdge display, 12th Gen Intel Core i5.",
     "laptops", "Dell Technologies", "NorthAm Wholesale", 1199.00, 750.00, 1.200, 0, "2023-02-01"),

    ("DEL-INS15-I5-8",    "Dell Inspiron 15 Intel i5 8GB/256GB",
     "Reliable everyday laptop with Full HD display and Windows 11 Home.",
     "laptops", "Dell Technologies", "NorthAm Wholesale", 599.00, 370.00, 1.740, 0, "2023-01-10"),

    ("DEL-LAT5540-I7-16", "Dell Latitude 5540 Business i7 16GB/512GB",
     "Business-class laptop with MIL-SPEC durability, TPM 2.0, Windows 11 Pro.",
     "laptops", "Dell Technologies", "NorthAm Wholesale", 1299.00, 830.00, 1.580, 0, "2023-05-15"),

    ("HP-SPX360-I7-16",   "HP Spectre x360 14\" i7 16GB/512GB OLED",
     "2-in-1 convertible with OLED display, Intel Evo platform, 360° hinge.",
     "laptops", "HP Inc", "NorthAm Wholesale", 1399.00, 890.00, 1.430, 0, "2023-03-28"),

    ("HP-ENV13-I5-8",     "HP Envy 13 Intel i5 8GB/512GB",
     "Slim and stylish everyday laptop. Full HD IPS display, Intel i5-1335U.",
     "laptops", "HP Inc", "NorthAm Wholesale", 849.00, 530.00, 1.270, 0, "2023-01-15"),

    ("HP-PAV15-I5-8",     "HP Pavilion 15 Intel i5 8GB/512GB FHD",
     "Versatile 15.6\" laptop for school and home. AMD or Intel options.",
     "laptops", "HP Inc", "NorthAm Wholesale", 649.00, 400.00, 1.750, 0, "2023-02-20"),

    ("HP-ELIT840-I7-32",  "HP EliteBook 840 G10 i7 32GB/1TB",
     "Enterprise-grade durability with AI-powered collaboration features.",
     "laptops", "HP Inc", "NorthAm Wholesale", 1549.00, 990.00, 1.380, 0, "2023-06-01"),

    # ── Audio & Headphones ────────────────────────────────────────────────────
    ("SNY-WH1000XM5-BLK", "Sony WH-1000XM5 Wireless Headphones Black",
     "Industry-leading noise cancellation, 30-hour battery, eight mic system.",
     "audio", "Sony", "TechSource Global", 349.00, 215.00, 0.250, 1, "2022-05-20"),

    ("SNY-WH1000XM5-SLV", "Sony WH-1000XM5 Wireless Headphones Silver",
     "Same class-leading ANC as the black model in a premium silver finish.",
     "audio", "Sony", "TechSource Global", 349.00, 215.00, 0.250, 0, "2022-05-20"),

    ("SNY-WF1000XM5-BLK", "Sony WF-1000XM5 Wireless Earbuds Black",
     "Best-in-class TWS earbuds: HD noise cancelling, LDAC support, 8hr battery.",
     "audio", "Sony", "TechSource Global", 279.00, 170.00, 0.005, 1, "2023-06-02"),

    ("SNY-WH-CH720N-BLK", "Sony WH-CH720N Noise Cancelling Headphones Black",
     "Lightweight ANC headphones with 35-hour battery at an accessible price.",
     "audio", "Sony", "TechSource Global", 149.00, 88.00, 0.192, 0, "2023-01-05"),

    ("BSE-QC45-BLK",      "Bose QuietComfort 45 Headphones Black",
     "Legendary Bose comfort with excellent ANC and balanced acoustic performance.",
     "audio", "Bose", "NorthAm Wholesale", 329.00, 200.00, 0.238, 1, "2021-09-23"),

    ("BSE-QC45-WHT",      "Bose QuietComfort 45 Headphones White Smoke",
     "Premium noise-cancelling headphones in an elegant white colorway.",
     "audio", "Bose", "NorthAm Wholesale", 329.00, 200.00, 0.238, 0, "2021-09-23"),

    ("BSE-QCE2-BLK",      "Bose QuietComfort Earbuds II Black",
     "World's best noise-cancelling earbuds. Personalized ANC and sound.",
     "audio", "Bose", "NorthAm Wholesale", 299.00, 182.00, 0.007, 0, "2022-09-06"),

    ("BSE-SND300-BLK",    "Bose SoundLink Flex Bluetooth Speaker Black",
     "Waterproof portable speaker with PositionIQ technology for outdoor use.",
     "audio", "Bose", "NorthAm Wholesale", 149.00, 88.00, 0.590, 0, "2021-09-14"),

    ("APL-APPRO2-WHT",    "Apple AirPods Pro 2nd Generation",
     "Active Noise Cancellation, Adaptive Audio, MagSafe charging case.",
     "audio", "Apple", "TechSource Global", 249.00, 155.00, 0.006, 1, "2022-09-23"),

    ("APL-APP3-WHT",      "Apple AirPods 3rd Generation",
     "Spatial Audio, Adaptive EQ, Lightning charging case. Water resistant.",
     "audio", "Apple", "TechSource Global", 179.00, 110.00, 0.005, 0, "2021-10-26"),

    # ── Cameras ───────────────────────────────────────────────────────────────
    ("CNY-EOSR6II-BODY",  "Canon EOS R6 Mark II Body",
     "40fps burst, 6K RAW video, IBIS, Dual Pixel CMOS AF II. Full-frame mirrorless.",
     "cameras", "Canon", "TechSource Global", 2499.00, 1600.00, 0.670, 1, "2022-11-02"),

    ("CNY-EOSR50-KIT",    "Canon EOS R50 + RF-S 18-45mm Kit",
     "Beginner-friendly APS-C mirrorless: 24.2MP, 4K video, fast AF, lightweight.",
     "cameras", "Canon", "TechSource Global", 679.00, 420.00, 0.375, 0, "2023-02-09"),

    ("CNY-EOSR100-KIT",   "Canon EOS R100 + RF-S 18-45mm Kit",
     "Entry-level mirrorless for first-time camera buyers. 24.1MP APS-C sensor.",
     "cameras", "Canon", "TechSource Global", 479.00, 295.00, 0.356, 0, "2023-06-27"),

    ("CNY-G7X3",          "Canon PowerShot G7X Mark III",
     "Premium compact camera popular with vloggers. 4K video, built-in ND filter.",
     "cameras", "Canon", "TechSource Global", 749.00, 465.00, 0.304, 0, "2019-08-28"),

    ("SNY-A74-BODY",      "Sony Alpha A7 IV Body",
     "Versatile full-frame mirrorless: 33MP BSI sensor, 4K 60p video, 759-point AF.",
     "cameras", "Sony", "TechSource Global", 2498.00, 1600.00, 0.659, 1, "2021-12-17"),

    ("SNY-A6700-BODY",    "Sony Alpha A6700 Body",
     "APS-C flagship: AI subject recognition, 4K 120p, 26MP stacked BSI sensor.",
     "cameras", "Sony", "TechSource Global", 1398.00, 880.00, 0.493, 0, "2023-07-28"),

    ("SNY-ZV1M2",         "Sony ZV-1 Mark II Vlog Camera",
     "Wide-angle vlog camera with one-touch cinematic look and 4K recording.",
     "cameras", "Sony", "TechSource Global", 749.00, 460.00, 0.256, 0, "2023-05-19"),

    ("SNY-A7C2-BODY",     "Sony Alpha A7C II Body Silver",
     "World's smallest full-frame camera with AI autofocus and 33MP sensor.",
     "cameras", "Sony", "TechSource Global", 2298.00, 1470.00, 0.514, 0, "2023-09-01"),

    # ── Kitchen Appliances ────────────────────────────────────────────────────
    ("DYS-V15ABS-GLD",    "Dyson V15 Detect Absolute Vacuum Cleaner Gold",
     "Laser reveals microscopic dust. Real-time particle counter. 60min battery.",
     "kitchen-appliances", "Dyson", "EuroDistrib GmbH", 699.00, 440.00, 3.100, 1, "2021-03-24"),

    ("DYS-V12SLIM-BLU",   "Dyson V12 Detect Slim Absolute Blue",
     "Lightweight cordless with laser dust detection. 60min runtime.",
     "kitchen-appliances", "Dyson", "EuroDistrib GmbH", 549.00, 345.00, 2.200, 0, "2022-04-06"),

    ("DYS-AIRSUP-BLK",    "Dyson Airwrap Multi-Styler Complete Black/Nickel",
     "Styles, waves, curls and dries using Coanda airflow. No extreme heat.",
     "kitchen-appliances", "Dyson", "EuroDistrib GmbH", 599.00, 375.00, 1.400, 1, "2022-09-21"),

    ("DYS-SPRNC-COP",     "Dyson Supersonic Hair Dryer Copper/Nickel",
     "Fast drying with intelligent heat control. Includes 5 styling attachments.",
     "kitchen-appliances", "Dyson", "EuroDistrib GmbH", 429.00, 265.00, 0.690, 0, "2022-07-13"),

    ("PHP-AIRXXL-BLK",    "Philips Airfryer XXL 7.2L Premium Black",
     "Family-sized air fryer with Fat Removal Technology. 1.4kg capacity.",
     "kitchen-appliances", "Philips", "EuroDistrib GmbH", 249.00, 150.00, 3.500, 1, "2022-01-15"),

    ("PHP-AIR5000-BLK",   "Philips Airfryer 5000 Series 4.1L Black",
     "QuickControl dial, 13 cooking functions. 4.1L for up to 4 people.",
     "kitchen-appliances", "Philips", "EuroDistrib GmbH", 179.00, 105.00, 2.800, 0, "2023-05-01"),

    ("PHP-ESS3200-SS",    "Philips 3200 Series Espresso Machine Stainless Steel",
     "Bean-to-cup fully automatic. LatteGo milk system. 5 coffee varieties.",
     "kitchen-appliances", "Philips", "EuroDistrib GmbH", 699.00, 435.00, 7.200, 0, "2021-08-10"),

    ("PHP-GC3929-SS",     "Philips PerfectCare 8000 Steam Iron",
     "OptimalTEMP technology — irons any fabric without temperature settings.",
     "kitchen-appliances", "Philips", "EuroDistrib GmbH", 89.00, 52.00, 1.500, 0, "2022-03-01"),

    ("LGE-NM2381BB",      "LG NeoChef 2.1 cu. ft. Counter Top Microwave Black",
     "Smart Inverter technology, EasyClean interior, 1200W. 2.1 cu ft.",
     "kitchen-appliances", "LG Electronics", "TechSource Global", 199.00, 120.00, 11.200, 0, "2022-11-15"),

    ("PHP-HR3655-BLK",    "Philips Blender with Turbo Pulse 700W Black",
     "ProBlend 5 crushing system, 2L jar, 700W motor. Dishwasher-safe parts.",
     "kitchen-appliances", "Philips", "EuroDistrib GmbH", 79.00, 46.00, 2.100, 0, "2023-02-28"),

    # ── Furniture & Décor ─────────────────────────────────────────────────────
    ("IKE-KALLAX-4X2-WHT","IKEA KALLAX Shelf Unit 4x2 White",
     "Versatile shelf unit that can be used as room divider or bookcase. 8 compartments.",
     "furniture", "IKEA", "Home Goods Direct", 199.00, 95.00, 31.000, 0, "2015-01-01"),

    ("IKE-KALLAX-2X2-WHT","IKEA KALLAX Shelf Unit 2x2 White",
     "Compact shelf unit, 4 compartments. Can be wall-mounted or floor-standing.",
     "furniture", "IKEA", "Home Goods Direct", 89.00, 42.00, 15.000, 0, "2015-01-01"),

    ("IKE-MALM-DESK-WHT", "IKEA MALM Writing Desk White",
     "Clean-lined desk with cable management hole. 140x65cm surface.",
     "furniture", "IKEA", "Home Goods Direct", 179.00, 85.00, 20.000, 0, "2017-06-01"),

    ("IKE-BEKANT-160-WHT","IKEA BEKANT Desk 160x80cm White",
     "Spacious work surface on sturdy steel frame. 10-year guarantee.",
     "furniture", "IKEA", "Home Goods Direct", 299.00, 140.00, 24.000, 0, "2014-01-01"),

    ("IKE-POANG-BRN",     "IKEA POANG Armchair Brown/Knisa Beige",
     "Iconic bent birch plywood armchair with layer-glued seat cushion.",
     "furniture", "IKEA", "Home Goods Direct", 149.00, 70.00, 10.000, 0, "2000-01-01"),

    ("IKE-FRIHETEN-GRY",  "IKEA FRIHETEN Sleeper Sofa with Storage Dark Gray",
     "Corner sofa bed with storage compartment. Seats 3, converts to double bed.",
     "furniture", "IKEA", "Home Goods Direct", 799.00, 380.00, 82.000, 0, "2014-01-01"),

    ("IKE-HEMNES-6DRW",   "IKEA HEMNES 6-Drawer Chest White",
     "Solid wood dresser in a timeless Scandinavian style. 108x131cm.",
     "furniture", "IKEA", "Home Goods Direct", 349.00, 165.00, 44.000, 0, "2003-01-01"),

    ("IKE-BILLY-WHT",     "IKEA BILLY Bookcase White 80x28x202cm",
     "World's most popular bookcase. Adjustable shelves, pressure mounted.",
     "furniture", "IKEA", "Home Goods Direct", 69.00, 32.00, 22.000, 0, "1979-01-01"),

    # ── Men's Clothing ────────────────────────────────────────────────────────
    ("NKE-DFIT-TEE-BLK-M","Nike Dri-FIT Training T-Shirt Black Men's M",
     "Sweat-wicking fabric keeps you dry during intense workouts. Regular fit.",
     "mens-clothing", "Nike", "AsiaManufacturing Co", 35.00, 12.00, 0.180, 0, "2023-01-01"),

    ("NKE-DFIT-TEE-BLK-L","Nike Dri-FIT Training T-Shirt Black Men's L",
     "Sweat-wicking fabric keeps you dry during intense workouts. Regular fit.",
     "mens-clothing", "Nike", "AsiaManufacturing Co", 35.00, 12.00, 0.195, 0, "2023-01-01"),

    ("NKE-DFIT-TEE-GRY-M","Nike Dri-FIT Training T-Shirt Gray Men's M",
     "Classic Nike Dri-FIT tee in cool gray. Machine washable.",
     "mens-clothing", "Nike", "AsiaManufacturing Co", 35.00, 12.00, 0.180, 0, "2023-01-01"),

    ("NKE-AM270-BLK-10",  "Nike Air Max 270 Men's Size 10 Black",
     "Lifestyle shoe with Max Air unit in the heel for all-day comfort.",
     "mens-clothing", "Nike", "AsiaManufacturing Co", 150.00, 62.00, 0.380, 0, "2023-03-01"),

    ("NKE-AM270-WHT-11",  "Nike Air Max 270 Men's Size 11 White",
     "Fresh white colorway of the popular Air Max 270 lifestyle sneaker.",
     "mens-clothing", "Nike", "AsiaManufacturing Co", 150.00, 62.00, 0.415, 0, "2023-03-01"),

    ("NKE-TECHFLEECE-M",  "Nike Tech Fleece Full-Zip Hoodie Gray Men's M",
     "Premium fleece with an innovative two-layer construction. Slim fit.",
     "mens-clothing", "Nike", "AsiaManufacturing Co", 110.00, 45.00, 0.540, 1, "2023-08-01"),

    ("ADI-UB22-WHT-10",   "Adidas Ultraboost 22 Men's Size 10 White",
     "Running shoe with Boost midsole for energy return. Primeknit upper.",
     "mens-clothing", "Adidas", "AsiaManufacturing Co", 189.00, 78.00, 0.345, 1, "2022-02-01"),

    ("ADI-UB22-BLK-11",   "Adidas Ultraboost 22 Men's Size 11 Black",
     "Core Black colorway. Same exceptional running performance as the white.",
     "mens-clothing", "Adidas", "AsiaManufacturing Co", 189.00, 78.00, 0.380, 0, "2022-02-01"),

    ("ADI-ESSHOODY-BLK-L","Adidas Essentials 3-Stripes Hoodie Black Men's L",
     "Classic 3-Stripes hoodie in fleece fabric. Kangaroo pocket, regular fit.",
     "mens-clothing", "Adidas", "AsiaManufacturing Co", 65.00, 26.00, 0.490, 0, "2023-01-01"),

    ("LVI-511-SLIM-32X30","Levi's 511 Slim Fit Jeans 32x30 Dark Rinse",
     "Sits below waist, slim through hip and thigh. Iconic Levi's denim.",
     "mens-clothing", "Levi's", "Textile Partners Ltd", 59.00, 22.00, 0.600, 0, "2022-06-01"),

    ("LVI-511-SLIM-34X32","Levi's 511 Slim Fit Jeans 34x32 Dark Rinse",
     "Same great slim fit in a longer inseam option.",
     "mens-clothing", "Levi's", "Textile Partners Ltd", 59.00, 22.00, 0.640, 0, "2022-06-01"),

    ("LVI-501-ORIG-32X30","Levi's 501 Original Fit Jeans 32x30 Light Stonewash",
     "The original jeans since 1873. Straight fit, button fly. Stonewashed.",
     "mens-clothing", "Levi's", "Textile Partners Ltd", 69.00, 26.00, 0.640, 0, "2022-06-01"),

    # ── Women's Clothing ──────────────────────────────────────────────────────
    ("NKE-AF1-WHT-7W",    "Nike Air Force 1 '07 Women's Size 7 White",
     "Timeless basketball-turned-streetwear icon in clean all-white leather.",
     "womens-clothing", "Nike", "AsiaManufacturing Co", 110.00, 45.00, 0.320, 1, "2023-01-01"),

    ("NKE-AF1-WHT-8W",    "Nike Air Force 1 '07 Women's Size 8 White",
     "Same iconic Air Force 1 in size 8. Triple white colorway.",
     "womens-clothing", "Nike", "AsiaManufacturing Co", 110.00, 45.00, 0.345, 0, "2023-01-01"),

    ("NKE-WINFLO10-PNK-8","Nike Winflo 10 Women's Running Shoes Size 8 Pink",
     "Supportive cushioning for long runs. Breathable mesh upper.",
     "womens-clothing", "Nike", "AsiaManufacturing Co", 90.00, 36.00, 0.295, 0, "2023-07-01"),

    ("NKE-ESSEN-LGG-BLK-S","Nike Sportswear Essential Leggings Black Women's S",
     "High-waisted leggings with side pocket. Cotton-blend, mid-rise.",
     "womens-clothing", "Nike", "AsiaManufacturing Co", 55.00, 20.00, 0.280, 0, "2023-01-01"),

    ("ADI-STANSM-WHT-7W", "Adidas Stan Smith Women's Size 7 White/Green",
     "Iconic tennis shoe worn since 1971. Perforated 3-Stripes, clean leather.",
     "womens-clothing", "Adidas", "AsiaManufacturing Co", 90.00, 36.00, 0.300, 0, "2023-01-01"),

    ("ADI-STANSM-WHT-8W", "Adidas Stan Smith Women's Size 8 White/Green",
     "Same legendary Stan Smith in size 8.",
     "womens-clothing", "Adidas", "AsiaManufacturing Co", 90.00, 36.00, 0.325, 0, "2023-01-01"),

    ("ADI-FALCON-WHT-7W", "Adidas Falcon Women's Size 7 White/Gray",
     "Chunky retro runner with contrast sole. Dad-shoe aesthetic.",
     "womens-clothing", "Adidas", "AsiaManufacturing Co", 100.00, 40.00, 0.370, 0, "2022-09-01"),

    ("ADI-BEL-LGG-BLK-M", "Adidas Believe This 2.0 Leggings Black Women's M",
     "7/8 length tight for training. AeroReady moisture-absorbing finish.",
     "womens-clothing", "Adidas", "AsiaManufacturing Co", 50.00, 18.00, 0.250, 0, "2023-01-01"),

    ("LVI-721-HIGH-27X30","Levi's 721 High Rise Skinny Jeans 27x30 Dark Indigo",
     "High rise with extra room through the hips and thighs for a true skinny.",
     "womens-clothing", "Levi's", "Textile Partners Ltd", 69.00, 26.00, 0.550, 0, "2022-06-01"),

    ("LVI-311-SHAP-28X30","Levi's 311 Shaping Skinny Jeans 28x30 Black",
     "Smoothing design gives a flattering fit through thigh and knee.",
     "womens-clothing", "Levi's", "Textile Partners Ltd", 59.00, 22.00, 0.530, 0, "2022-06-01"),

    # ── Sports & Outdoors ─────────────────────────────────────────────────────
    ("NKE-ELITE-BB-7",    "Nike Elite Competition Basketball Size 7",
     "Official NBA game ball. Deep pebble channel design for grip.",
     "sports", "Nike", "AsiaManufacturing Co", 150.00, 60.00, 0.623, 0, "2023-01-01"),

    ("NKE-PROELITE-BB",   "Nike Pro Elite 2.0 Basketball",
     "Tournament-grade ball with exclusive React foam and Hyperfuse technology.",
     "sports", "Nike", "AsiaManufacturing Co", 169.00, 68.00, 0.623, 0, "2023-01-01"),

    ("NKE-HYPERSPEED-JR", "Nike HyperSpeed Jump Rope Adjustable",
     "Steel cable with foam handles. Adjustable length, ball bearing swivel.",
     "sports", "Nike", "AsiaManufacturing Co", 29.00, 10.00, 0.190, 0, "2023-01-01"),

    ("NKE-COMBAT-GV-M",   "Nike Combat Boxing Gloves 14oz Blue",
     "Layered foam padding for wrist and knuckle protection. Hook-and-loop closure.",
     "sports", "Nike", "AsiaManufacturing Co", 60.00, 22.00, 0.795, 0, "2023-01-01"),

    ("NKE-VAPOR-TBALL-4", "Nike Vapor Extra Duty Tennis Balls (4-pack)",
     "Extra duty felt for hard-court play. WTA and ATP approved.",
     "sports", "Nike", "NorthAm Wholesale", 12.00, 4.00, 0.230, 0, "2023-01-01"),

    ("ADI-PRED-SOCCER-5", "Adidas Predator Edge Soccer Ball Size 5",
     "FIFA Quality Pro certified. Thermally bonded seamless construction.",
     "sports", "Adidas", "AsiaManufacturing Co", 35.00, 13.00, 0.430, 0, "2022-09-01"),

    ("ADI-TEAM-RUGBY-5",  "Adidas Team Rugby Ball Size 5",
     "Official size and weight. High-grip surface for wet conditions.",
     "sports", "Adidas", "AsiaManufacturing Co", 45.00, 16.00, 0.430, 0, "2022-09-01"),

    ("ADI-YOGA-MAT-6MM",  "Adidas ADYG-10100 Yoga Mat 6mm Black",
     "Textured surface for grip. NBR foam, 6mm thickness. Includes carry strap.",
     "sports", "Adidas", "AsiaManufacturing Co", 45.00, 16.00, 1.100, 0, "2022-01-01"),

    ("ADI-STAD-3-WH",     "Adidas Starlancer VI Training Football White Size 5",
     "Durable TPU surface for all-weather training. Machine stitched.",
     "sports", "Adidas", "AsiaManufacturing Co", 25.00, 9.00, 0.420, 0, "2022-01-01"),

    ("NKE-WGHT-GLOVES-S", "Nike Fundamental Weightlifting Gloves Small",
     "Palm padding for heavy lifts. Open-back design for breathability.",
     "sports", "Nike", "AsiaManufacturing Co", 22.00, 7.00, 0.150, 0, "2023-01-01"),

    # ── Beauty & Personal Care ────────────────────────────────────────────────
    ("LOR-RVTLFT-SERUM",  "L'Oreal Revitalift 1.5% Pure Hyaluronic Acid Serum 30ml",
     "Visibly plumps and reduces wrinkles in 1 week. Fragrance-free.",
     "beauty", "L'Oreal", "Beauty Supply Chain", 29.00, 8.00, 0.080, 1, "2021-03-01"),

    ("LOR-RVTLFT-CREAM",  "L'Oreal Revitalift Anti-Wrinkle Day Cream SPF30 50ml",
     "Pro-Retinol and Centella Asiatica formula. Firms and smooths skin.",
     "beauty", "L'Oreal", "Beauty Supply Chain", 24.00, 7.00, 0.105, 0, "2021-03-01"),

    ("LOR-ELVIVE-SHAMP",  "L'Oreal Elvive Total Repair 5 Shampoo 400ml",
     "5 problems, 1 solution: repairs damage, reduces breakage, adds shine.",
     "beauty", "L'Oreal", "Beauty Supply Chain", 8.00, 2.50, 0.430, 0, "2022-01-01"),

    ("LOR-ELVIVE-COND",   "L'Oreal Elvive Total Repair 5 Conditioner 400ml",
     "Complements the shampoo with deep conditioning for damaged hair.",
     "beauty", "L'Oreal", "Beauty Supply Chain", 8.00, 2.50, 0.440, 0, "2022-01-01"),

    ("LOR-TRUEMATCH-W2",  "L'Oreal True Match Foundation W2 Natural Ivory 30ml",
     "Hyaluronic acid infused. Up to 24H hydration. SPF 17. 45 shades.",
     "beauty", "L'Oreal", "Beauty Supply Chain", 14.00, 4.00, 0.080, 0, "2022-01-01"),

    ("LOR-INFAL-LIPCRAY", "L'Oreal Infallible Matte Lip Crayon 110 Caramel Rebel",
     "Precise liner and lipstick in one. 24H wear, matte finish.",
     "beauty", "L'Oreal", "Beauty Supply Chain", 12.00, 3.50, 0.020, 0, "2022-01-01"),

    ("LOR-VOLUM-MASC",    "L'Oreal Voluminous Original Mascara Carbon Black",
     "Up to 5x more volume in one coat. Clump-free formula. Washable.",
     "beauty", "L'Oreal", "Beauty Supply Chain", 10.00, 3.00, 0.040, 0, "2022-01-01"),

    ("DYS-CORRALE-BLK",   "Dyson Corrale Straightener Black/Purple",
     "Flexing plates shape hair more precisely using half the heat. Cordless.",
     "beauty", "Dyson", "EuroDistrib GmbH", 499.00, 315.00, 0.670, 1, "2020-09-08"),

    ("PHP-HP8698-BLK",    "Philips StyleCare Prestige Auto-Curler Black",
     "Auto-rotating barrel: choose direction, temperature, and timer.",
     "beauty", "Philips", "EuroDistrib GmbH", 149.00, 88.00, 0.510, 0, "2021-06-01"),

    ("PHP-BT9690-BLK",    "Philips Norelco OneBlade 360 Face+Body Trimmer",
     "Trim, edge, and shave any length of hair. Works on wet or dry skin.",
     "beauty", "Philips", "EuroDistrib GmbH", 59.00, 32.00, 0.250, 0, "2022-09-01"),

    # ── Books & Media ─────────────────────────────────────────────────────────
    ("BK-ATOMIC-HABITS",  "Atomic Habits by James Clear — Paperback",
     "An easy and proven way to build good habits and break bad ones.",
     "books", "Penguin Random House", "Media Distributors Inc", 18.00, 5.50, 0.380, 1, "2018-10-16"),

    ("BK-ZERO-TO-ONE",    "Zero to One by Peter Thiel — Paperback",
     "Notes on startups, or how to build the future. Essential for founders.",
     "books", "Penguin Random House", "Media Distributors Inc", 17.00, 5.00, 0.310, 0, "2014-09-16"),

    ("BK-CLEAN-CODE",     "Clean Code by Robert C. Martin — Paperback",
     "A handbook of agile software craftsmanship. Required reading for devs.",
     "books", "Penguin Random House", "Media Distributors Inc", 45.00, 14.00, 0.800, 0, "2008-08-01"),

    ("BK-DESIGN-PATT",    "Design Patterns: Elements of Reusable OO Software",
     "The Gang of Four classic. 23 essential patterns every developer must know.",
     "books", "Penguin Random House", "Media Distributors Inc", 55.00, 17.00, 0.900, 0, "1994-11-10"),

    ("BK-LEAN-STARTUP",   "The Lean Startup by Eric Ries — Paperback",
     "How today's entrepreneurs use continuous innovation to create businesses.",
     "books", "Penguin Random House", "Media Distributors Inc", 19.00, 6.00, 0.370, 0, "2011-09-13"),

    ("BK-LEARNING-PY",    "Learning Python 5th Edition — O'Reilly",
     "Comprehensive guide to Python 3. Over 1500 pages of hands-on exercises.",
     "books", "O'Reilly Media", "Media Distributors Inc", 59.00, 19.00, 1.100, 0, "2013-07-06"),

    ("BK-PSYCH-MONEY",    "The Psychology of Money by Morgan Housel",
     "Timeless lessons on wealth, greed, and happiness. 19 short stories.",
     "books", "Penguin Random House", "Media Distributors Inc", 20.00, 6.50, 0.340, 0, "2020-09-08"),

    ("BK-AI-SUPERPOW",    "AI Superpowers by Kai-Fu Lee — Paperback",
     "China, Silicon Valley, and the new world order of artificial intelligence.",
     "books", "Penguin Random House", "Media Distributors Inc", 17.00, 5.00, 0.320, 0, "2018-09-25"),
]

# ── Customers ────────────────────────────────────────────────────────────────

CUSTOMERS = [
    ("Alice Thompson",   "alice.thompson@example.com",   "USA",           "retail"),
    ("Bob Martinez",     "bob.martinez@example.com",     "USA",           "wholesale"),
    ("Carol Lee",        "carol.lee@example.com",        "Canada",        "vip"),
    ("David Kim",        "david.kim@example.com",        "South Korea",   "retail"),
    ("Emma Wilson",      "emma.wilson@example.com",      "UK",            "vip"),
    ("Frank Chen",       "frank.chen@example.com",       "Australia",     "retail"),
    ("Grace Patel",      "grace.patel@example.com",      "India",         "retail"),
    ("Henry Brown",      "henry.brown@example.com",      "USA",           "wholesale"),
    ("Isabella Garcia",  "isabella.garcia@example.com",  "Spain",         "retail"),
    ("James Taylor",     "james.taylor@example.com",     "UK",            "retail"),
    ("Karen White",      "karen.white@example.com",      "Germany",       "vip"),
    ("Liam Jackson",     "liam.jackson@example.com",     "USA",           "retail"),
    ("Maya Nguyen",      "maya.nguyen@example.com",      "Vietnam",       "retail"),
    ("Nathan Davis",     "nathan.davis@example.com",     "Canada",        "wholesale"),
    ("Olivia Scott",     "olivia.scott@example.com",     "Australia",     "retail"),
    ("Peter Johnson",    "peter.johnson@example.com",    "USA",           "vip"),
    ("Quinn Adams",      "quinn.adams@example.com",      "France",        "retail"),
    ("Rachel Evans",     "rachel.evans@example.com",     "UK",            "retail"),
    ("Samuel Harris",    "samuel.harris@example.com",    "USA",           "wholesale"),
    ("Tina Rossi",       "tina.rossi@example.com",       "Italy",         "retail"),
    ("Uma Sharma",       "uma.sharma@example.com",       "India",         "retail"),
    ("Victor Müller",    "victor.muller@example.com",    "Germany",       "vip"),
    ("Wendy Clark",      "wendy.clark@example.com",      "USA",           "retail"),
    ("Xavier Rodriguez", "xavier.rodriguez@example.com", "Mexico",        "retail"),
    ("Yuki Tanaka",      "yuki.tanaka@example.com",      "Japan",         "vip"),
    ("Zoe Anderson",     "zoe.anderson@example.com",     "Sweden",        "retail"),
    ("Aaron Brooks",     "aaron.brooks@example.com",     "USA",           "wholesale"),
    ("Bella Turner",     "bella.turner@example.com",     "Netherlands",   "retail"),
    ("Chris Park",       "chris.park@example.com",       "South Korea",   "retail"),
    ("Diana Foster",     "diana.foster@example.com",     "UK",            "retail"),
]

# ── Review Templates ──────────────────────────────────────────────────────────

REVIEW_TEMPLATES = {
    5: [
        ("Absolutely love it!", "Best purchase I've made this year. Exceeded all expectations."),
        ("Outstanding quality", "Premium build quality and performance. Worth every penny."),
        ("Highly recommend!", "This product has transformed my daily routine. A must-buy."),
        ("Perfect in every way", "Arrived quickly, packaged well, and performs flawlessly."),
        ("Game changer",        "I was skeptical at first but this truly delivers on its promise."),
    ],
    4: [
        ("Very good product",   "Solid quality and performs well. Minor issues but overall great."),
        ("Great value",         "A bit pricey but the quality justifies the cost. Very happy."),
        ("Would recommend",     "Does exactly what it says on the tin. Happy with my purchase."),
        ("Almost perfect",      "Very good but a couple of small things could be improved."),
        ("Impressed",           "Better than I expected. Will likely buy again."),
    ],
    3: [
        ("Decent but not great","It does the job but doesn't blow me away. Average experience."),
        ("Mixed feelings",      "Some things I love, some things I don't. Average overall."),
        ("Okay for the price",  "You get what you pay for. Not exceptional but functional."),
        ("Could be better",     "Has potential but needs improvement in a few key areas."),
        ("Meets expectations",  "Does what it says, nothing more, nothing less."),
    ],
    2: [
        ("Disappointed",        "Expected more for this price. Several issues after first week."),
        ("Below expectations",  "The product description was misleading. Not as advertised."),
        ("Needs improvement",   "Build quality is poor. Would not buy again at this price."),
        ("Had issues",          "Required contacting support twice in the first month. Frustrating."),
    ],
    1: [
        ("Terrible experience", "Stopped working after 2 weeks. Very disappointed."),
        ("Do not buy",          "Complete waste of money. Returned immediately."),
        ("Defective product",   "Arrived damaged. Customer service was unhelpful."),
    ],
}


# ── Seeder Functions ─────────────────────────────────────────────────────────

def _insert_categories(conn) -> dict[str, int]:
    """Insert categories and return slug→id map."""
    slug_to_id: dict[str, int] = {}
    for name, slug, parent_slug, description in CATEGORIES:
        parent_id = slug_to_id.get(parent_slug) if parent_slug else None
        cur = conn.execute(
            "INSERT INTO categories (name, slug, parent_id, description) VALUES (?,?,?,?)",
            (name, slug, parent_id, description),
        )
        slug_to_id[slug] = cur.lastrowid
    logger.info(f"Inserted {len(CATEGORIES)} categories.")
    return slug_to_id


def _insert_brands(conn) -> dict[str, int]:
    brand_to_id: dict[str, int] = {}
    for name, country, website, founded, tier in BRANDS:
        cur = conn.execute(
            "INSERT INTO brands (name, country_of_origin, website, founded_year, tier) VALUES (?,?,?,?,?)",
            (name, country, website, founded, tier),
        )
        brand_to_id[name] = cur.lastrowid
    logger.info(f"Inserted {len(BRANDS)} brands.")
    return brand_to_id


def _insert_suppliers(conn) -> dict[str, int]:
    sup_to_id: dict[str, int] = {}
    for name, email, country, lead_time, reliability in SUPPLIERS:
        cur = conn.execute(
            "INSERT INTO suppliers (name, contact_email, country, lead_time_days, reliability_score) VALUES (?,?,?,?,?)",
            (name, email, country, lead_time, reliability),
        )
        sup_to_id[name] = cur.lastrowid
    logger.info(f"Inserted {len(SUPPLIERS)} suppliers.")
    return sup_to_id


def _insert_warehouses(conn) -> list[int]:
    ids = []
    for name, city, country, capacity in WAREHOUSES:
        cur = conn.execute(
            "INSERT INTO warehouses (name, city, country, capacity) VALUES (?,?,?,?)",
            (name, city, country, capacity),
        )
        ids.append(cur.lastrowid)
    logger.info(f"Inserted {len(WAREHOUSES)} warehouses.")
    return ids


def _insert_products(conn, category_map, brand_map, supplier_map) -> dict[str, int]:
    """Insert all products and return sku→id map."""
    sku_to_id: dict[str, int] = {}
    for (sku, name, description, cat_slug, brand_name, supplier_name,
         base_price, cost_price, weight_kg, is_featured, launch_date) in PRODUCTS:
        cur = conn.execute(
            """INSERT INTO products
               (sku, name, description, category_id, brand_id, supplier_id,
                base_price, cost_price, weight_kg, is_featured, launch_date)
               VALUES (?,?,?,?,?,?,?,?,?,?,?)""",
            (sku, name, description,
             category_map[cat_slug],
             brand_map[brand_name],
             supplier_map[supplier_name],
             base_price, cost_price, weight_kg, is_featured, launch_date),
        )
        sku_to_id[sku] = cur.lastrowid
    logger.info(f"Inserted {len(PRODUCTS)} products.")
    return sku_to_id


def _insert_attributes(conn, sku_to_id: dict[str, int]) -> None:
    """Derive and insert product attributes from product data."""
    attrs: list[tuple] = []

    for sku, name, *_ in PRODUCTS:
        pid = sku_to_id[sku]
        name_lower = name.lower()

        # Color
        for color in ["black", "white", "silver", "gold", "blue", "pink", "gray", "cream", "violet", "purple", "beige", "red", "green"]:
            if color in name_lower:
                attrs.append((pid, "color", color.title()))
                break

        # Storage for phones/laptops
        for storage in ["64gb", "128gb", "256gb", "512gb", "1tb", "2tb"]:
            if storage in name_lower.replace(" ", ""):
                attrs.append((pid, "storage", storage.upper()))
                break

        # RAM
        for ram in ["8gb", "16gb", "18gb", "32gb", "36gb"]:
            if ram in name_lower.replace(" ", ""):
                attrs.append((pid, "ram", ram.upper()))
                break

        # Size for clothing
        for size in [" xs", " s ", " m ", " l ", " xl", "size 7", "size 8", "size 10", "size 11", "32x30", "34x32", "27x30", "28x30"]:
            if size in name_lower:
                attrs.append((pid, "size", size.strip()))
                break

        # Connectivity
        if "wireless" in name_lower or "bluetooth" in name_lower or "wi-fi" in name_lower:
            attrs.append((pid, "connectivity", "Wireless"))
        if "5g" in name_lower:
            attrs.append((pid, "connectivity", "5G"))
        if "usb-c" in name_lower:
            attrs.append((pid, "connectivity", "USB-C"))

        # Material
        if "titanium" in name_lower:
            attrs.append((pid, "material", "Titanium"))
        elif "leather" in name_lower:
            attrs.append((pid, "material", "Leather"))
        elif "fleece" in name_lower:
            attrs.append((pid, "material", "Fleece"))
        elif "denim" in name_lower or "jeans" in name_lower:
            attrs.append((pid, "material", "Denim"))

        # Country of manufacture (infer from supplier)
        attrs.append((pid, "warranty_years", str(random.choice([1, 1, 1, 2, 2]))))

    conn.executemany(
        "INSERT INTO product_attributes (product_id, attribute_name, attribute_value) VALUES (?,?,?)",
        attrs,
    )
    logger.info(f"Inserted {len(attrs)} product attributes.")


def _insert_inventory(conn, product_ids: list[int], warehouse_ids: list[int]) -> None:
    rows = []
    for pid in product_ids:
        # Each product stocked in 2-4 warehouses
        for wid in random.sample(warehouse_ids, k=random.randint(2, 4)):
            qty = random.randint(0, 500)
            reorder = random.randint(10, 50)
            restock = datetime.now() - timedelta(days=random.randint(1, 90))
            rows.append((pid, wid, qty, reorder, reorder * 3, restock.isoformat()))

    conn.executemany(
        """INSERT OR IGNORE INTO inventory
           (product_id, warehouse_id, quantity_on_hand, reorder_point, reorder_quantity, last_restocked_at)
           VALUES (?,?,?,?,?,?)""",
        rows,
    )
    logger.info(f"Inserted {len(rows)} inventory records.")


def _insert_customers(conn) -> list[int]:
    ids = []
    for name, email, country, segment in CUSTOMERS:
        joined = datetime(2021, 1, 1) + timedelta(days=random.randint(0, 900))
        cur = conn.execute(
            "INSERT INTO customers (name, email, country, customer_segment, created_at) VALUES (?,?,?,?,?)",
            (name, email, country, segment, joined.isoformat()),
        )
        ids.append(cur.lastrowid)
    logger.info(f"Inserted {len(CUSTOMERS)} customers.")
    return ids


def _insert_orders_and_items(conn, customer_ids: list[int], product_ids: list[int],
                              all_prices: dict[int, float]) -> None:
    start = datetime(2022, 1, 1)
    end = datetime.now()           # extend to today so "this year" queries always have data
    delta = (end - start).days

    statuses = ["delivered", "delivered", "delivered", "delivered", "delivered",
                "delivered", "delivered", "shipped", "pending", "cancelled"]

    total_items = 0
    for i in range(300):
        cid = random.choice(customer_ids)
        created = start + timedelta(days=random.randint(0, delta))
        status = random.choice(statuses)
        # Clamp recent orders: if created is within the last 3 days, keep as pending
        if (end - created).days < 3:
            status = "pending"
        order_number = f"ORD-{created.year:04d}-{i+1:05d}"

        shipped_at = None
        delivered_at = None
        if status in ("shipped", "delivered"):
            shipped_at = created + timedelta(days=random.randint(1, 5))
        if status == "delivered":
            delivered_at = shipped_at + timedelta(days=random.randint(1, 14))

        # Build line items
        n_items = random.randint(1, 5)
        selected_pids = random.sample(product_ids, k=min(n_items, len(product_ids)))
        total = 0.0
        discount = round(random.uniform(0, 15), 2) if random.random() < 0.3 else 0.0

        line_items = []
        for pid in selected_pids:
            qty = random.randint(1, 4)
            unit_price = all_prices[pid]
            disc_pct = random.choice([0, 0, 0, 5, 10, 15]) if random.random() < 0.2 else 0
            total += qty * unit_price * (1 - disc_pct / 100)
            line_items.append((pid, qty, unit_price, disc_pct))

        total = round(total, 2)

        # Insert order and immediately capture its rowid
        cur = conn.execute(
            """INSERT INTO orders
               (order_number, customer_id, status, total_amount, discount_amount,
                shipping_country, created_at, shipped_at, delivered_at)
               VALUES (?,?,?,?,?,?,?,?,?)""",
            (order_number, cid, status, total, discount,
             random.choice(["USA", "UK", "Germany", "Canada", "Australia", "France"]),
             created.isoformat(),
             shipped_at.isoformat() if shipped_at else None,
             delivered_at.isoformat() if delivered_at else None),
        )
        oid = cur.lastrowid

        # Insert line items linked to this order
        conn.executemany(
            "INSERT INTO order_items (order_id, product_id, quantity, unit_price, discount_percent) VALUES (?,?,?,?,?)",
            [(oid, pid, qty, up, dp) for pid, qty, up, dp in line_items],
        )
        total_items += len(line_items)

    logger.info(f"Inserted 300 orders and {total_items} order items.")


def _insert_reviews(conn, product_ids: list[int], customer_ids: list[int]) -> None:
    rows = []
    start = datetime(2022, 1, 1)
    end = datetime.now()
    delta = (end - start).days

    for _ in range(400):
        pid = random.choice(product_ids)
        cid = random.choice(customer_ids)
        rating = random.choices([5, 4, 3, 2, 1], weights=[40, 30, 15, 10, 5])[0]
        title, body = random.choice(REVIEW_TEMPLATES[rating])
        verified = 1 if random.random() < 0.7 else 0
        helpful = random.randint(0, 50)
        created = start + timedelta(days=random.randint(0, delta))
        rows.append((pid, cid, rating, title, body, verified, helpful, created.isoformat()))

    conn.executemany(
        """INSERT INTO product_reviews
           (product_id, customer_id, rating, title, body, is_verified_purchase, helpful_votes, created_at)
           VALUES (?,?,?,?,?,?,?,?)""",
        rows,
    )
    logger.info(f"Inserted {len(rows)} product reviews.")


def _insert_pricing_history(conn, product_ids: list[int], all_prices: dict[int, float]) -> None:
    rows = []
    for pid in random.sample(product_ids, k=min(60, len(product_ids))):
        current = all_prices[pid]
        # 1-3 historical price changes
        for j in range(random.randint(1, 3)):
            old_price = round(current * random.uniform(0.85, 1.20), 2)
            eff_date = date(2022, 1, 1) + timedelta(days=random.randint(0, (date.today() - date(2022, 1, 1)).days))
            reason = random.choice([
                "Promotional discount", "Price adjustment", "Supplier cost change",
                "Seasonal sale", "Competitor pricing", "Launch price",
            ])
            rows.append((pid, old_price, current, eff_date.isoformat(), reason))

    conn.executemany(
        "INSERT INTO pricing_history (product_id, old_price, new_price, effective_date, reason) VALUES (?,?,?,?,?)",
        rows,
    )
    logger.info(f"Inserted {len(rows)} pricing history records.")


def generate_and_seed(reset: bool = False) -> None:
    """
    Main entry point. Creates schema (if needed) and seeds all tables.
    If reset=True, drops and recreates the database file first.
    """
    import os
    from core.config import get_settings
    settings = get_settings()
    db_path = settings.database_path

    if reset and os.path.exists(db_path):
        os.remove(db_path)
        logger.info(f"Removed existing database: {db_path}")

    # Apply schema
    schema_file = os.path.join(os.path.dirname(__file__), "schema.sql")
    with open(schema_file, "r") as f:
        schema_sql = f.read()

    from database.connection import execute_schema, get_connection
    execute_schema(schema_sql)

    with get_connection(row_factory=False) as conn:
        # Check if already seeded
        count = conn.execute("SELECT COUNT(*) FROM products").fetchone()[0]
        if count > 0 and not reset:
            logger.info(f"Database already has {count} products. Skipping seed (use --reset to re-seed).")
            return

        cat_map = _insert_categories(conn)
        brand_map = _insert_brands(conn)
        sup_map = _insert_suppliers(conn)
        wh_ids = _insert_warehouses(conn)

        sku_to_id = _insert_products(conn, cat_map, brand_map, sup_map)
        product_ids = list(sku_to_id.values())
        # PRODUCTS tuple index 6 = base_price
        all_prices = {sku_to_id[p[0]]: p[6] for p in PRODUCTS}

        _insert_attributes(conn, sku_to_id)
        _insert_inventory(conn, product_ids, wh_ids)

        customer_ids = _insert_customers(conn)
        _insert_orders_and_items(conn, customer_ids, product_ids, all_prices)
        _insert_reviews(conn, product_ids, customer_ids)
        _insert_pricing_history(conn, product_ids, all_prices)

    logger.info("Database seeding complete.")
