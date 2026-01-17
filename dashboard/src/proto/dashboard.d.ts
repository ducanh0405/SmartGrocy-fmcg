import * as $protobuf from "protobufjs";
import Long = require("long");
/** Namespace datastorm. */
export namespace datastorm {

    /** Namespace dashboard. */
    namespace dashboard {

        /** Properties of a MarketTick. */
        interface IMarketTick {

            /** MarketTick symbol */
            symbol?: (string|null);

            /** MarketTick price */
            price?: (number|null);

            /** MarketTick volume */
            volume?: (number|null);

            /** MarketTick timestamp */
            timestamp?: (number|Long|null);

            /** MarketTick momentum */
            momentum?: (number|null);
        }

        /** Represents a MarketTick. */
        class MarketTick implements IMarketTick {

            /**
             * Constructs a new MarketTick.
             * @param [properties] Properties to set
             */
            constructor(properties?: datastorm.dashboard.IMarketTick);

            /** MarketTick symbol. */
            public symbol: string;

            /** MarketTick price. */
            public price: number;

            /** MarketTick volume. */
            public volume: number;

            /** MarketTick timestamp. */
            public timestamp: (number|Long);

            /** MarketTick momentum. */
            public momentum: number;

            /**
             * Creates a new MarketTick instance using the specified properties.
             * @param [properties] Properties to set
             * @returns MarketTick instance
             */
            public static create(properties?: datastorm.dashboard.IMarketTick): datastorm.dashboard.MarketTick;

            /**
             * Encodes the specified MarketTick message. Does not implicitly {@link datastorm.dashboard.MarketTick.verify|verify} messages.
             * @param message MarketTick message or plain object to encode
             * @param [writer] Writer to encode to
             * @returns Writer
             */
            public static encode(message: datastorm.dashboard.IMarketTick, writer?: $protobuf.Writer): $protobuf.Writer;

            /**
             * Encodes the specified MarketTick message, length delimited. Does not implicitly {@link datastorm.dashboard.MarketTick.verify|verify} messages.
             * @param message MarketTick message or plain object to encode
             * @param [writer] Writer to encode to
             * @returns Writer
             */
            public static encodeDelimited(message: datastorm.dashboard.IMarketTick, writer?: $protobuf.Writer): $protobuf.Writer;

            /**
             * Decodes a MarketTick message from the specified reader or buffer.
             * @param reader Reader or buffer to decode from
             * @param [length] Message length if known beforehand
             * @returns MarketTick
             * @throws {Error} If the payload is not a reader or valid buffer
             * @throws {$protobuf.util.ProtocolError} If required fields are missing
             */
            public static decode(reader: ($protobuf.Reader|Uint8Array), length?: number): datastorm.dashboard.MarketTick;

            /**
             * Decodes a MarketTick message from the specified reader or buffer, length delimited.
             * @param reader Reader or buffer to decode from
             * @returns MarketTick
             * @throws {Error} If the payload is not a reader or valid buffer
             * @throws {$protobuf.util.ProtocolError} If required fields are missing
             */
            public static decodeDelimited(reader: ($protobuf.Reader|Uint8Array)): datastorm.dashboard.MarketTick;

            /**
             * Verifies a MarketTick message.
             * @param message Plain object to verify
             * @returns `null` if valid, otherwise the reason why it is not
             */
            public static verify(message: { [k: string]: any }): (string|null);

            /**
             * Creates a MarketTick message from a plain object. Also converts values to their respective internal types.
             * @param object Plain object
             * @returns MarketTick
             */
            public static fromObject(object: { [k: string]: any }): datastorm.dashboard.MarketTick;

            /**
             * Creates a plain object from a MarketTick message. Also converts values to other types if specified.
             * @param message MarketTick
             * @param [options] Conversion options
             * @returns Plain object
             */
            public static toObject(message: datastorm.dashboard.MarketTick, options?: $protobuf.IConversionOptions): { [k: string]: any };

            /**
             * Converts this MarketTick to JSON.
             * @returns JSON object
             */
            public toJSON(): { [k: string]: any };

            /**
             * Gets the default type url for MarketTick
             * @param [typeUrlPrefix] your custom typeUrlPrefix(default "type.googleapis.com")
             * @returns The default type url
             */
            public static getTypeUrl(typeUrlPrefix?: string): string;
        }

        /** Properties of a SystemHealth. */
        interface ISystemHealth {

            /** SystemHealth serviceId */
            serviceId?: (string|null);

            /** SystemHealth cpuUsage */
            cpuUsage?: (number|null);

            /** SystemHealth ramUsage */
            ramUsage?: (number|null);

            /** SystemHealth status */
            status?: (string|null);

            /** SystemHealth timestamp */
            timestamp?: (number|Long|null);

            /** SystemHealth msgQueueDepth */
            msgQueueDepth?: (number|null);
        }

        /** Represents a SystemHealth. */
        class SystemHealth implements ISystemHealth {

            /**
             * Constructs a new SystemHealth.
             * @param [properties] Properties to set
             */
            constructor(properties?: datastorm.dashboard.ISystemHealth);

            /** SystemHealth serviceId. */
            public serviceId: string;

            /** SystemHealth cpuUsage. */
            public cpuUsage: number;

            /** SystemHealth ramUsage. */
            public ramUsage: number;

            /** SystemHealth status. */
            public status: string;

            /** SystemHealth timestamp. */
            public timestamp: (number|Long);

            /** SystemHealth msgQueueDepth. */
            public msgQueueDepth: number;

            /**
             * Creates a new SystemHealth instance using the specified properties.
             * @param [properties] Properties to set
             * @returns SystemHealth instance
             */
            public static create(properties?: datastorm.dashboard.ISystemHealth): datastorm.dashboard.SystemHealth;

            /**
             * Encodes the specified SystemHealth message. Does not implicitly {@link datastorm.dashboard.SystemHealth.verify|verify} messages.
             * @param message SystemHealth message or plain object to encode
             * @param [writer] Writer to encode to
             * @returns Writer
             */
            public static encode(message: datastorm.dashboard.ISystemHealth, writer?: $protobuf.Writer): $protobuf.Writer;

            /**
             * Encodes the specified SystemHealth message, length delimited. Does not implicitly {@link datastorm.dashboard.SystemHealth.verify|verify} messages.
             * @param message SystemHealth message or plain object to encode
             * @param [writer] Writer to encode to
             * @returns Writer
             */
            public static encodeDelimited(message: datastorm.dashboard.ISystemHealth, writer?: $protobuf.Writer): $protobuf.Writer;

            /**
             * Decodes a SystemHealth message from the specified reader or buffer.
             * @param reader Reader or buffer to decode from
             * @param [length] Message length if known beforehand
             * @returns SystemHealth
             * @throws {Error} If the payload is not a reader or valid buffer
             * @throws {$protobuf.util.ProtocolError} If required fields are missing
             */
            public static decode(reader: ($protobuf.Reader|Uint8Array), length?: number): datastorm.dashboard.SystemHealth;

            /**
             * Decodes a SystemHealth message from the specified reader or buffer, length delimited.
             * @param reader Reader or buffer to decode from
             * @returns SystemHealth
             * @throws {Error} If the payload is not a reader or valid buffer
             * @throws {$protobuf.util.ProtocolError} If required fields are missing
             */
            public static decodeDelimited(reader: ($protobuf.Reader|Uint8Array)): datastorm.dashboard.SystemHealth;

            /**
             * Verifies a SystemHealth message.
             * @param message Plain object to verify
             * @returns `null` if valid, otherwise the reason why it is not
             */
            public static verify(message: { [k: string]: any }): (string|null);

            /**
             * Creates a SystemHealth message from a plain object. Also converts values to their respective internal types.
             * @param object Plain object
             * @returns SystemHealth
             */
            public static fromObject(object: { [k: string]: any }): datastorm.dashboard.SystemHealth;

            /**
             * Creates a plain object from a SystemHealth message. Also converts values to other types if specified.
             * @param message SystemHealth
             * @param [options] Conversion options
             * @returns Plain object
             */
            public static toObject(message: datastorm.dashboard.SystemHealth, options?: $protobuf.IConversionOptions): { [k: string]: any };

            /**
             * Converts this SystemHealth to JSON.
             * @returns JSON object
             */
            public toJSON(): { [k: string]: any };

            /**
             * Gets the default type url for SystemHealth
             * @param [typeUrlPrefix] your custom typeUrlPrefix(default "type.googleapis.com")
             * @returns The default type url
             */
            public static getTypeUrl(typeUrlPrefix?: string): string;
        }

        /** Properties of a ForecastUpdate. */
        interface IForecastUpdate {

            /** ForecastUpdate symbol */
            symbol?: (string|null);

            /** ForecastUpdate predictedPrice */
            predictedPrice?: (number|null);

            /** ForecastUpdate confidenceScore */
            confidenceScore?: (number|null);

            /** ForecastUpdate trendDirection */
            trendDirection?: (string|null);

            /** ForecastUpdate reasoningSummary */
            reasoningSummary?: (string|null);

            /** ForecastUpdate targetTimestamp */
            targetTimestamp?: (number|Long|null);
        }

        /** Represents a ForecastUpdate. */
        class ForecastUpdate implements IForecastUpdate {

            /**
             * Constructs a new ForecastUpdate.
             * @param [properties] Properties to set
             */
            constructor(properties?: datastorm.dashboard.IForecastUpdate);

            /** ForecastUpdate symbol. */
            public symbol: string;

            /** ForecastUpdate predictedPrice. */
            public predictedPrice: number;

            /** ForecastUpdate confidenceScore. */
            public confidenceScore: number;

            /** ForecastUpdate trendDirection. */
            public trendDirection: string;

            /** ForecastUpdate reasoningSummary. */
            public reasoningSummary: string;

            /** ForecastUpdate targetTimestamp. */
            public targetTimestamp: (number|Long);

            /**
             * Creates a new ForecastUpdate instance using the specified properties.
             * @param [properties] Properties to set
             * @returns ForecastUpdate instance
             */
            public static create(properties?: datastorm.dashboard.IForecastUpdate): datastorm.dashboard.ForecastUpdate;

            /**
             * Encodes the specified ForecastUpdate message. Does not implicitly {@link datastorm.dashboard.ForecastUpdate.verify|verify} messages.
             * @param message ForecastUpdate message or plain object to encode
             * @param [writer] Writer to encode to
             * @returns Writer
             */
            public static encode(message: datastorm.dashboard.IForecastUpdate, writer?: $protobuf.Writer): $protobuf.Writer;

            /**
             * Encodes the specified ForecastUpdate message, length delimited. Does not implicitly {@link datastorm.dashboard.ForecastUpdate.verify|verify} messages.
             * @param message ForecastUpdate message or plain object to encode
             * @param [writer] Writer to encode to
             * @returns Writer
             */
            public static encodeDelimited(message: datastorm.dashboard.IForecastUpdate, writer?: $protobuf.Writer): $protobuf.Writer;

            /**
             * Decodes a ForecastUpdate message from the specified reader or buffer.
             * @param reader Reader or buffer to decode from
             * @param [length] Message length if known beforehand
             * @returns ForecastUpdate
             * @throws {Error} If the payload is not a reader or valid buffer
             * @throws {$protobuf.util.ProtocolError} If required fields are missing
             */
            public static decode(reader: ($protobuf.Reader|Uint8Array), length?: number): datastorm.dashboard.ForecastUpdate;

            /**
             * Decodes a ForecastUpdate message from the specified reader or buffer, length delimited.
             * @param reader Reader or buffer to decode from
             * @returns ForecastUpdate
             * @throws {Error} If the payload is not a reader or valid buffer
             * @throws {$protobuf.util.ProtocolError} If required fields are missing
             */
            public static decodeDelimited(reader: ($protobuf.Reader|Uint8Array)): datastorm.dashboard.ForecastUpdate;

            /**
             * Verifies a ForecastUpdate message.
             * @param message Plain object to verify
             * @returns `null` if valid, otherwise the reason why it is not
             */
            public static verify(message: { [k: string]: any }): (string|null);

            /**
             * Creates a ForecastUpdate message from a plain object. Also converts values to their respective internal types.
             * @param object Plain object
             * @returns ForecastUpdate
             */
            public static fromObject(object: { [k: string]: any }): datastorm.dashboard.ForecastUpdate;

            /**
             * Creates a plain object from a ForecastUpdate message. Also converts values to other types if specified.
             * @param message ForecastUpdate
             * @param [options] Conversion options
             * @returns Plain object
             */
            public static toObject(message: datastorm.dashboard.ForecastUpdate, options?: $protobuf.IConversionOptions): { [k: string]: any };

            /**
             * Converts this ForecastUpdate to JSON.
             * @returns JSON object
             */
            public toJSON(): { [k: string]: any };

            /**
             * Gets the default type url for ForecastUpdate
             * @param [typeUrlPrefix] your custom typeUrlPrefix(default "type.googleapis.com")
             * @returns The default type url
             */
            public static getTypeUrl(typeUrlPrefix?: string): string;
        }

        /** Properties of a DashboardEvent. */
        interface IDashboardEvent {

            /** DashboardEvent marketTick */
            marketTick?: (datastorm.dashboard.IMarketTick|null);

            /** DashboardEvent systemHealth */
            systemHealth?: (datastorm.dashboard.ISystemHealth|null);

            /** DashboardEvent forecastUpdate */
            forecastUpdate?: (datastorm.dashboard.IForecastUpdate|null);
        }

        /** Represents a DashboardEvent. */
        class DashboardEvent implements IDashboardEvent {

            /**
             * Constructs a new DashboardEvent.
             * @param [properties] Properties to set
             */
            constructor(properties?: datastorm.dashboard.IDashboardEvent);

            /** DashboardEvent marketTick. */
            public marketTick?: (datastorm.dashboard.IMarketTick|null);

            /** DashboardEvent systemHealth. */
            public systemHealth?: (datastorm.dashboard.ISystemHealth|null);

            /** DashboardEvent forecastUpdate. */
            public forecastUpdate?: (datastorm.dashboard.IForecastUpdate|null);

            /** DashboardEvent payload. */
            public payload?: ("marketTick"|"systemHealth"|"forecastUpdate");

            /**
             * Creates a new DashboardEvent instance using the specified properties.
             * @param [properties] Properties to set
             * @returns DashboardEvent instance
             */
            public static create(properties?: datastorm.dashboard.IDashboardEvent): datastorm.dashboard.DashboardEvent;

            /**
             * Encodes the specified DashboardEvent message. Does not implicitly {@link datastorm.dashboard.DashboardEvent.verify|verify} messages.
             * @param message DashboardEvent message or plain object to encode
             * @param [writer] Writer to encode to
             * @returns Writer
             */
            public static encode(message: datastorm.dashboard.IDashboardEvent, writer?: $protobuf.Writer): $protobuf.Writer;

            /**
             * Encodes the specified DashboardEvent message, length delimited. Does not implicitly {@link datastorm.dashboard.DashboardEvent.verify|verify} messages.
             * @param message DashboardEvent message or plain object to encode
             * @param [writer] Writer to encode to
             * @returns Writer
             */
            public static encodeDelimited(message: datastorm.dashboard.IDashboardEvent, writer?: $protobuf.Writer): $protobuf.Writer;

            /**
             * Decodes a DashboardEvent message from the specified reader or buffer.
             * @param reader Reader or buffer to decode from
             * @param [length] Message length if known beforehand
             * @returns DashboardEvent
             * @throws {Error} If the payload is not a reader or valid buffer
             * @throws {$protobuf.util.ProtocolError} If required fields are missing
             */
            public static decode(reader: ($protobuf.Reader|Uint8Array), length?: number): datastorm.dashboard.DashboardEvent;

            /**
             * Decodes a DashboardEvent message from the specified reader or buffer, length delimited.
             * @param reader Reader or buffer to decode from
             * @returns DashboardEvent
             * @throws {Error} If the payload is not a reader or valid buffer
             * @throws {$protobuf.util.ProtocolError} If required fields are missing
             */
            public static decodeDelimited(reader: ($protobuf.Reader|Uint8Array)): datastorm.dashboard.DashboardEvent;

            /**
             * Verifies a DashboardEvent message.
             * @param message Plain object to verify
             * @returns `null` if valid, otherwise the reason why it is not
             */
            public static verify(message: { [k: string]: any }): (string|null);

            /**
             * Creates a DashboardEvent message from a plain object. Also converts values to their respective internal types.
             * @param object Plain object
             * @returns DashboardEvent
             */
            public static fromObject(object: { [k: string]: any }): datastorm.dashboard.DashboardEvent;

            /**
             * Creates a plain object from a DashboardEvent message. Also converts values to other types if specified.
             * @param message DashboardEvent
             * @param [options] Conversion options
             * @returns Plain object
             */
            public static toObject(message: datastorm.dashboard.DashboardEvent, options?: $protobuf.IConversionOptions): { [k: string]: any };

            /**
             * Converts this DashboardEvent to JSON.
             * @returns JSON object
             */
            public toJSON(): { [k: string]: any };

            /**
             * Gets the default type url for DashboardEvent
             * @param [typeUrlPrefix] your custom typeUrlPrefix(default "type.googleapis.com")
             * @returns The default type url
             */
            public static getTypeUrl(typeUrlPrefix?: string): string;
        }
    }
}
