from typing import Any, Literal

from pydantic import BaseModel, Field

Action = Literal['record', 'inspect', 'train', 'inference', 'evaluate']
GripperCommand = Literal['open', 'close', 'toggle']


class GripperRequest(BaseModel):
    command: GripperCommand


class LaunchRequest(BaseModel):
    action: Action
    policy: str = 'bc'
    overrides: dict[str, Any] = Field(default_factory=dict)
    trials: str | None = None
    confirm: bool = False


class ValidateRequest(BaseModel):
    policy: str = 'bc'
    overrides: dict[str, Any] = Field(default_factory=dict)


class CommandRequest(BaseModel):
    action: Action
    policy: str = 'bc'
    overrides: dict[str, Any] = Field(default_factory=dict)
    trials: str | None = None


class DatasetPreviewRequest(BaseModel):
    policy: str = 'bc'
    root: str | None = None


class StopRequest(BaseModel):
    id: str


class ConfigPreviewRequest(BaseModel):
    policy: str = 'bc'
    files: dict[str, str] = Field(default_factory=dict)


class ConfigPatchRequest(BaseModel):
    file: str
    path: str
    value: Any
    content: str | None = None


class ConfigSaveFile(BaseModel):
    path: str
    content: str
    hash: str


class ConfigSaveRequest(BaseModel):
    policy: str = 'bc'
    files: list[ConfigSaveFile] = Field(default_factory=list)
