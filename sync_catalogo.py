#!/usr/bin/env python3
"""
Script de sincronización del catálogo de USA Import para la tienda Iré.
- Consulta https://www.usaimport.com.ar/api/products
- Excluye productos agotados (stock <= 0, no visible, sin precio)
- Normaliza categorías (limpia duplicados por mayúsculas/minúsculas, etiquetas de estado)
- Guarda en /storage/emulated/0/short/ire_web/productos.json
"""

import json
import requests
import re
from datetime import datetime
from collections import defaultdict

API_URL = "https://www.usaimport.com.ar/api/products"
OUTPUT_PATH = "/storage/emulated/0/short/ire_web/productos.json"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Linux; Android 10; Mobile) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36",
    "Accept": "application/json",
}

# Normalización de categorías: mapea variantes sucias a nombres limpios
CATEGORY_NORMALIZATION = {
    "skin care ": "Skin Care",
    "skin care": "Skin Care",
    "perfumes estandar": "Perfumes Estándar",
    "perfumería": "Perfumería",
    "maquillaje": "Maquillaje",
    "belleza y cuidado personal": "Belleza y Cuidado Personal",
    "accesorios para celular": "Accesorios Celular",
    "celulares": "Celulares",
    "iphone": "iPhone",
    "tecnología": "Tecnología",
    "tv y audio": "TV y Audio",
    "electrodomésticos": "Electrodomésticos",
    "hogar": "Hogar",
    "vapers": "Vapers",
    "scooter y motos": "Scooters y Motos",
    "seguridad": "Seguridad",
    "ofertas": "Ofertas",
}

def normalize_category(raw: str) -> str:
    """Limpia y normaliza el nombre de categoría."""
    if not raw:
        return "Sin categoría"
    cleaned = raw.strip()
    lower = cleaned.lower()
    for key, value in CATEGORY_NORMALIZATION.items():
        if key.lower() == lower:
            return value
    return cleaned.title()

def normalize_image_url(url: str) -> str:
    """Asegura que la imagen sea URL absoluta."""
    if not url:
        return ""
    if url.startswith("http"):
        return url
    if url.startswith("/"):
        return "https://www.usaimport.com.ar" + url
    return "https://www.usaimport.com.ar/" + url.lstrip("/")

def is_product_valid(product: dict) -> bool:
    """Verifica si el producto debe incluirse (tiene stock, visible, precio válido)."""
    stock = product.get("stock", 0)
    if stock <= 0:
        return False
    if not product.get("is_visible", True):
        return False
    if not product.get("is_price_visible", True):
        return False
    price = product.get("price_offer") if product.get("price_offer") else product.get("price", 0)
    if price <= 0:
        return False
    return True

def extract_products(data: dict) -> list:
    """Extrae y normaliza productos válidos."""
    products = []
    for p in data.get("products", []):
        if not is_product_valid(p):
            continue
        
        price = p.get("price_offer") if p.get("price_offer") else p.get("price", 0)
        image = p.get("image", "")
        if not image and p.get("images"):
            image = p["images"][0]
        
        products.append({
            "id": f"USI-{p['id']}",
            "source_id": p["id"],
            "name": p["name"].strip(),
            "category": normalize_category(p.get("category", "")),
            "base_price": int(price),
            "image": normalize_image_url(image),
            "stock": int(p.get("stock", 0)),
            "unit": "unidad",
            "description": p.get("name", "").strip(),
            "slug": p.get("slug", "")
        })
    return products

def main():
    print(f"[{datetime.now().isoformat()}] Iniciando sincronización desde {API_URL}...")
    
    try:
        resp = requests.get(API_URL, headers=HEADERS, timeout=60)
        resp.raise_for_status()
        data = resp.json()
    except Exception as e:
        print(f"ERROR: No se pudo obtener la API: {e}")
        return 1
    
    products = extract_products(data)
    print(f"Productos válidos (stock > 0): {len(products)}")
    
    cats = defaultdict(int)
    for p in products:
        cats[p["category"]] += 1
    
    print("\nCategorías y cantidades:")
    for cat, count in sorted(cats.items()):
        print(f"  {cat}: {count}")
    
    products.sort(key=lambda x: (x["category"], x["name"]))
    
    output = {
        "version": "3.0",
        "source": API_URL,
        "synced_at": datetime.now().isoformat(),
        "total_products": len(products),
        "categories": sorted(cats.keys()),
        "category_counts": dict(cats),
        "products": products
    }
    
    try:
        with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
            json.dump(output, f, ensure_ascii=False, indent=2)
        print(f"\n✓ Guardado en {OUTPUT_PATH}")
    except Exception as e:
        print(f"ERROR guardando archivo: {e}")
        return 1
    
    return 0

if __name__ == "__main__":
    exit(main())
