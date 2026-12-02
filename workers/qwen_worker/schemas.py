from pydantic import BaseModel, ConfigDict, Field, field_validator


class GenerationMetadata(BaseModel):
    model_config = ConfigDict(extra="forbid")

    text: str = Field(min_length=1, max_length=1200)
    reference_text: str = Field(max_length=4000)
    language: str = Field(min_length=1, max_length=40)
    x_vector_only_mode: bool

    @field_validator("text", "language")
    @classmethod
    def reject_blank_values(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("O campo não pode estar vazio.")
        return value.strip()

    @field_validator("reference_text")
    @classmethod
    def normalize_reference_text(cls, value: str) -> str:
        return value.strip()
