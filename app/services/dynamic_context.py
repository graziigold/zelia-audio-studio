from typing import Any


class DynamicContextBuilder:

    @staticmethod
    def build(
        geographic_context: dict[str, Any],
        nearby_places: list[dict[str, Any]],
    ) -> dict[str, Any]:

        reference_point = None

        valid_places = [
            place
            for place in nearby_places
            if place.get("name")
            and isinstance(place.get("distance"), (int, float))
            and place["distance"] <= 2000
        ]

        if valid_places:
            reference_point = min(
                valid_places,
                key=lambda place: place["distance"],
            )

        location_phrase = None

        if reference_point:
            location_phrase = (
                f"nas proximidades de {reference_point['name']}"
            )
        elif geographic_context.get("neighborhood"):
            location_phrase = (
                f"na região de {geographic_context['neighborhood']}"
            )
        elif geographic_context.get("street"):
            location_phrase = (
                f"nas proximidades da {geographic_context['street']}"
            )

        return {
            "city": geographic_context.get("city"),
            "street": geographic_context.get("street"),
            "neighborhood": geographic_context.get("neighborhood"),
            "district": geographic_context.get("district"),
            "reference_point": (
                reference_point["name"] if reference_point else None
            ),
            "reference_distance_meters": (
                reference_point["distance"] if reference_point else None
            ),
            "location_phrase": location_phrase,
        }
