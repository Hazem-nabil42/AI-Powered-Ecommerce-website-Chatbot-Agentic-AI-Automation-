from __future__ import annotations

from apps.core.constants import ARABIC_CATEGORIES


class TaxonomyMapper:
    def __init__(self) -> None:
        self._mapping = {
            "electronics": "إلكترونيات",
            "jawwalat": "جوالات",
            "clothing": "ملابس",
            "beauty-care": "جمال وعناية",
            "shoes": "أحذية",
            "home-appliances": "أجهزة منزلية",
            "watches": "ساعات",
            "kitchen-tools": "أدوات مطبخ",
            "phone-accessories": "إكسسوارات الجوالات",
            "baby-supplies": "مستلزمات أطفال",
            "car-supplies": "مستلزمات سيارات",
            "miscellaneous": "منوعات",
            "beauty": "جمال وعناية",
            "home-kitchen": "أجهزة منزلية",
            "fashion-men": "ملابس",
            "fashion-women": "ملابس",
            "baby": "مستلزمات أطفال",
            "toys": "منوعات",
            "fashion/view-all-kids-clothing": "ملابس",
            "fashion/men": "ملابس",
            "fashion/women": "ملابس",
            "fashion/kids": "ملابس",
            "sports-outdoors": "منوعات",
            "sports-and-outdoors": "منوعات",
            "automotive": "مستلزمات سيارات",
            "health-personal-care": "جمال وعناية",
            "stationery": "منوعات",
            "book-store": "منوعات",
            "automotive-store": "مستلزمات سيارات",
            "noon-supermarket": "منوعات",
            "الكترونيات": "إلكترونيات",
            "إلكترونيات": "إلكترونيات",
            "جوالات": "جوالات",
            "هواتف": "جوالات",
            "ملابس": "ملابس",
            "ازياء": "ملابس",
            "جمال": "جمال وعناية",
            "عناية": "جمال وعناية",
            "أحذية": "أحذية",
            "احذية": "أحذية",
            "منزلية": "أجهزة منزلية",
            "ساعات": "ساعات",
            "مطبخ": "أدوات مطبخ",
            "اكسسوارات": "إكسسوارات الجوالات",
            "إكسسوارات": "إكسسوارات الجوالات",
            "أطفال": "مستلزمات أطفال",
            "سيارات": "مستلزمات سيارات",
            "منوعات": "منوعات",
            "الجمال والعطور": "جمال وعناية",
            "المنزل": "أجهزة منزلية",
            "البقالة": "منوعات",
            "أزياء الرجال": "ملابس",
            "أزياء النساء": "ملابس",
            "البيبي": "مستلزمات أطفال",
            "الألعاب": "منوعات",
            "أزياء الأولاد": "ملابس",
            "الرياضة": "منوعات",
            "الصحة والتغذية": "جمال وعناية",
            "القرطاسية": "منوعات",
            "الكتب والميديا": "منوعات",
            "السيارات": "مستلزمات سيارات",
        }

    def map_category(self, source_label: str | None) -> tuple[str, float] | None:
        if not source_label:
            return None
        normalized = source_label.strip()
        direct = self._mapping.get(normalized)
        if direct:
            return (direct, 1.0)
        lowered = normalized.lower()
        for key, value in self._mapping.items():
            if key.lower() in lowered:
                return (value, 0.8)
        return None

    def has_coverage_for_all_categories(self) -> bool:
        return set(ARABIC_CATEGORIES).issubset(set(self._mapping.values()))
