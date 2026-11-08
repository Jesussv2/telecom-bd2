"""Modelos de entrada; se prohíben propiedades adicionales."""

from typing import Any
from pydantic import BaseModel, Field, ConfigDict, StrictInt


class Login(BaseModel):
    model_config = ConfigDict(extra="forbid")
    username: str = Field(min_length=1, max_length=60)
    password: str = Field(min_length=1, max_length=200)


class Values(BaseModel):
    model_config = ConfigDict(extra="forbid")
    values: dict[str, Any]


class Contract(BaseModel):
    model_config = ConfigDict(extra="forbid")
    contract: dict[str, Any]
    line: dict[str, Any]


class UserCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    username: str = Field(min_length=3, max_length=60)
    display: str = Field(min_length=2, max_length=120)
    role: str = Field(pattern="^(operator|reader)$")
    admin: bool = False
    password: str = Field(min_length=12, max_length=200)


class UserUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    display: str = Field(min_length=2, max_length=120)
    role: str = Field(pattern="^(operator|reader)$")
    admin: bool = False
    active: bool = True


class PasswordChange(BaseModel):
    model_config = ConfigDict(extra="forbid")
    current: str = Field(min_length=1, max_length=200)
    password: str = Field(min_length=12, max_length=200)


class PasswordReset(BaseModel):
    model_config = ConfigDict(extra="forbid")
    password: str = Field(min_length=12, max_length=200)


class Repair(BaseModel):
    model_config = ConfigDict(extra="forbid")
    collection: str
    key: str = Field(pattern="^[a-f0-9]{24}$")
    replacements: dict[str, StrictInt]
    reason: str = Field(min_length=10, max_length=300)
