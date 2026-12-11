import httpx

from app.core.config import settings


class GeographicContextError(Exception):
    """Erro controlado ao consultar o contexto geográfico."""


class GeographicContextService:
    BASE_URL = "https://api.geoapify.com"

    def __init__(self):
        self.timeout = settings.geoapify_timeout_seconds
        self.api_key = settings.geoapify_api_key
        self.radius = settings.geoapify_places_radius_meters

    async def resolve(self, latitude: float, longitude: float) -> dict:
        if not self.api_key:
            raise GeographicContextError(
                "Serviço de localização não configurado."
            )

        if not (-90 <= latitude <= 90):
            raise GeographicContextError("Latitude inválida.")

        if not (-180 <= longitude <= 180):
            raise GeographicContextError("Longitude inválida.")

        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.get(
                    f"{self.BASE_URL}/v1/geocode/reverse",
                    params={
                        "lat": latitude,
                        "lon": longitude,
                        "format": "json",
                        "lang": "pt",
                        "limit": 1,
                        "apiKey": self.api_key,
                    },
                )

                response.raise_for_status()
                data = response.json()

            results = data.get("results", [])

            if not results:
                return {
                    "resolved": False,
                    "street": None,
                    "neighborhood": None,
                    "district": None,
                    "city": None,
                    "country": None,
                }

            result = results[0]

            return {
                "resolved": True,
                "street": result.get("street"),
                "neighborhood": (
                    result.get("suburb")
                    or result.get("neighbourhood")
                ),
                "district": result.get("district"),
                "city": result.get("city"),
                "country": result.get("country"),
            }

        except httpx.TimeoutException:
            raise GeographicContextError(
                "Tempo limite excedido ao consultar localização."
            ) from None

        except httpx.HTTPStatusError:
            raise GeographicContextError(
                "Não foi possível consultar a localização."
            ) from None

        except httpx.RequestError:
            raise GeographicContextError(
                "Falha de comunicação com o serviço de localização."
            ) from None

    async def find_nearby(
        self,
        latitude: float,
        longitude: float,
        limit: int = 10,
    ) -> list:
        if not self.api_key:
            raise GeographicContextError(
                "Serviço de localização não configurado."
            )

        if not (-90 <= latitude <= 90):
            raise GeographicContextError("Latitude inválida.")

        if not (-180 <= longitude <= 180):
            raise GeographicContextError("Longitude inválida.")

        if not 1 <= limit <= 20:
            raise GeographicContextError("Limite de resultados inválido.")

        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.get(
                    f"{self.BASE_URL}/v2/places",
                    params={
                        "categories": (
                            "commercial,catering,service,"
                            "healthcare,public_transport,tourism,leisure"
                        ),
                        "filter": (
                            f"circle:{longitude},{latitude},{self.radius}"
                        ),
                        "bias": f"proximity:{longitude},{latitude}",
                        "limit": limit,
                        "lang": "pt",
                        "apiKey": self.api_key,
                    },
                )

                response.raise_for_status()
                data = response.json()

            features = data.get("features", [])
            print("GEOAPIFY PLACES STATUS:", response.status_code)
            print("GEOAPIFY PLACES RESULTADOS:", len(features))
            print("GEOAPIFY PLACES ERRO:", data.get("message"))

            places = []

            for feature in data.get("features", []):
                place = feature.get("properties", {})

                places.append({
                    "name": place.get("name"),
                    "categories": place.get("categories", []),
                    "distance": place.get("distance"),
                    "street": place.get("street"),
                    "city": place.get("city"),
                    "address": place.get("formatted"),
                })

            return places

        except httpx.TimeoutException:
            raise GeographicContextError(
                "Tempo limite excedido ao buscar lugares próximos."
            ) from None

        except httpx.HTTPStatusError:
            raise GeographicContextError(
                "Não foi possível buscar lugares próximos."
            ) from None

        except httpx.RequestError:
            raise GeographicContextError(
                "Falha de comunicação com o serviço de localização."
            ) from None
