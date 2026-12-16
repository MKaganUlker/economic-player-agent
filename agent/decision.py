"""The gate between the LLM and the simulation: only a reply that passes here may act."""

from typing import Annotated, Literal, Union

from pydantic import BaseModel, ConfigDict, Field, TypeAdapter, ValidationError

from simulation.capabilities import CAPABILITIES


class Strict(BaseModel):
    model_config = ConfigDict(strict=True)  # "5000" is text, not a number


class AllocateCapital(Strict):
    amount: float = Field(gt=0, allow_inf_nan=False)
    asset: Literal["stocks"] = "stocks"


class DevelopCapability(Strict):
    capability: Literal[tuple(CAPABILITIES)]


class StartSideProject(Strict):
    project: Literal["ai_tool", "mobile_app", "saas", "automation_service"]


class OptimizeLifestyle(Strict):
    area: Literal["general"]


class NoParameters(Strict):
    pass


class Invest(Strict):
    thought: str
    action: Literal["allocate_capital"]
    parameters: AllocateCapital


class Develop(Strict):
    thought: str
    action: Literal["develop_capability"]
    parameters: DevelopCapability


class Start(Strict):
    thought: str
    action: Literal["start_side_project"]
    parameters: StartSideProject


class Optimize(Strict):
    thought: str
    action: Literal["optimize_lifestyle"]
    parameters: OptimizeLifestyle


class Wait(Strict):
    thought: str
    action: Literal["do_nothing"]
    parameters: NoParameters = NoParameters()


# "action" decides which parameter rules apply.
_REPLY = TypeAdapter(
    Annotated[
        Union[Invest, Develop, Start, Optimize, Wait], Field(discriminator="action")
    ]
)


class InvalidReply(ValueError):
    """The model's reply broke the rules; the message is written for the model to read."""


def parse_reply(text: str) -> dict:
    try:
        return _REPLY.validate_json(text).model_dump()
    except ValidationError as error:
        raise InvalidReply(
            "; ".join(
                f"{'.'.join(map(str, item['loc'])) or 'reply'}: {item['msg']}"
                for item in error.errors()
            )
        ) from error
