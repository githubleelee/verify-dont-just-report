# -*- coding: utf-8 -*-
"""Realtime voice sessions in AgentScope.

The model side of a voice session: realtime models, their cards and
events, transports and VAD. The agent that ties them together is
:class:`agentscope.agent.RealtimeAgent`.
"""
from ._playout import PlayoutPosition
from ._transport import (
    AudioFrame,
    ControlFrame,
    ControlFrameType,
    LocalAudioTransport,
    TransportBase,
    TransportFrame,
)

__all__ = [
    # Model
    # Transport
    "TransportBase",
    "LocalAudioTransport",
    "TransportFrame",
    "AudioFrame",
    "ControlFrame",
    "ControlFrameType",
    "PlayoutPosition",
    # Turn taking
    # Model events
]
