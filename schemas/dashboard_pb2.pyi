from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from collections.abc import Mapping as _Mapping
from typing import ClassVar as _ClassVar, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class MarketTick(_message.Message):
    __slots__ = ("symbol", "price", "volume", "timestamp", "momentum")
    SYMBOL_FIELD_NUMBER: _ClassVar[int]
    PRICE_FIELD_NUMBER: _ClassVar[int]
    VOLUME_FIELD_NUMBER: _ClassVar[int]
    TIMESTAMP_FIELD_NUMBER: _ClassVar[int]
    MOMENTUM_FIELD_NUMBER: _ClassVar[int]
    symbol: str
    price: float
    volume: float
    timestamp: int
    momentum: float
    def __init__(self, symbol: _Optional[str] = ..., price: _Optional[float] = ..., volume: _Optional[float] = ..., timestamp: _Optional[int] = ..., momentum: _Optional[float] = ...) -> None: ...

class SystemHealth(_message.Message):
    __slots__ = ("service_id", "cpu_usage", "ram_usage", "status", "timestamp", "msg_queue_depth")
    SERVICE_ID_FIELD_NUMBER: _ClassVar[int]
    CPU_USAGE_FIELD_NUMBER: _ClassVar[int]
    RAM_USAGE_FIELD_NUMBER: _ClassVar[int]
    STATUS_FIELD_NUMBER: _ClassVar[int]
    TIMESTAMP_FIELD_NUMBER: _ClassVar[int]
    MSG_QUEUE_DEPTH_FIELD_NUMBER: _ClassVar[int]
    service_id: str
    cpu_usage: float
    ram_usage: float
    status: str
    timestamp: int
    msg_queue_depth: int
    def __init__(self, service_id: _Optional[str] = ..., cpu_usage: _Optional[float] = ..., ram_usage: _Optional[float] = ..., status: _Optional[str] = ..., timestamp: _Optional[int] = ..., msg_queue_depth: _Optional[int] = ...) -> None: ...

class ForecastUpdate(_message.Message):
    __slots__ = ("symbol", "predicted_price", "confidence_score", "trend_direction", "reasoning_summary", "target_timestamp")
    SYMBOL_FIELD_NUMBER: _ClassVar[int]
    PREDICTED_PRICE_FIELD_NUMBER: _ClassVar[int]
    CONFIDENCE_SCORE_FIELD_NUMBER: _ClassVar[int]
    TREND_DIRECTION_FIELD_NUMBER: _ClassVar[int]
    REASONING_SUMMARY_FIELD_NUMBER: _ClassVar[int]
    TARGET_TIMESTAMP_FIELD_NUMBER: _ClassVar[int]
    symbol: str
    predicted_price: float
    confidence_score: float
    trend_direction: str
    reasoning_summary: str
    target_timestamp: int
    def __init__(self, symbol: _Optional[str] = ..., predicted_price: _Optional[float] = ..., confidence_score: _Optional[float] = ..., trend_direction: _Optional[str] = ..., reasoning_summary: _Optional[str] = ..., target_timestamp: _Optional[int] = ...) -> None: ...

class DashboardEvent(_message.Message):
    __slots__ = ("market_tick", "system_health", "forecast_update")
    MARKET_TICK_FIELD_NUMBER: _ClassVar[int]
    SYSTEM_HEALTH_FIELD_NUMBER: _ClassVar[int]
    FORECAST_UPDATE_FIELD_NUMBER: _ClassVar[int]
    market_tick: MarketTick
    system_health: SystemHealth
    forecast_update: ForecastUpdate
    def __init__(self, market_tick: _Optional[_Union[MarketTick, _Mapping]] = ..., system_health: _Optional[_Union[SystemHealth, _Mapping]] = ..., forecast_update: _Optional[_Union[ForecastUpdate, _Mapping]] = ...) -> None: ...
