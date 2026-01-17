/*eslint-disable block-scoped-var, id-length, no-control-regex, no-magic-numbers, no-prototype-builtins, no-redeclare, no-shadow, no-var, sort-vars*/
"use strict";

var $protobuf = require("protobufjs/minimal");

// Common aliases
var $Reader = $protobuf.Reader, $Writer = $protobuf.Writer, $util = $protobuf.util;

// Exported root namespace
var $root = $protobuf.roots["default"] || ($protobuf.roots["default"] = {});

$root.datastorm = (function() {

    /**
     * Namespace datastorm.
     * @exports datastorm
     * @namespace
     */
    var datastorm = {};

    datastorm.dashboard = (function() {

        /**
         * Namespace dashboard.
         * @memberof datastorm
         * @namespace
         */
        var dashboard = {};

        dashboard.MarketTick = (function() {

            /**
             * Properties of a MarketTick.
             * @memberof datastorm.dashboard
             * @interface IMarketTick
             * @property {string|null} [symbol] MarketTick symbol
             * @property {number|null} [price] MarketTick price
             * @property {number|null} [volume] MarketTick volume
             * @property {number|Long|null} [timestamp] MarketTick timestamp
             * @property {number|null} [momentum] MarketTick momentum
             */

            /**
             * Constructs a new MarketTick.
             * @memberof datastorm.dashboard
             * @classdesc Represents a MarketTick.
             * @implements IMarketTick
             * @constructor
             * @param {datastorm.dashboard.IMarketTick=} [properties] Properties to set
             */
            function MarketTick(properties) {
                if (properties)
                    for (var keys = Object.keys(properties), i = 0; i < keys.length; ++i)
                        if (properties[keys[i]] != null)
                            this[keys[i]] = properties[keys[i]];
            }

            /**
             * MarketTick symbol.
             * @member {string} symbol
             * @memberof datastorm.dashboard.MarketTick
             * @instance
             */
            MarketTick.prototype.symbol = "";

            /**
             * MarketTick price.
             * @member {number} price
             * @memberof datastorm.dashboard.MarketTick
             * @instance
             */
            MarketTick.prototype.price = 0;

            /**
             * MarketTick volume.
             * @member {number} volume
             * @memberof datastorm.dashboard.MarketTick
             * @instance
             */
            MarketTick.prototype.volume = 0;

            /**
             * MarketTick timestamp.
             * @member {number|Long} timestamp
             * @memberof datastorm.dashboard.MarketTick
             * @instance
             */
            MarketTick.prototype.timestamp = $util.Long ? $util.Long.fromBits(0,0,false) : 0;

            /**
             * MarketTick momentum.
             * @member {number} momentum
             * @memberof datastorm.dashboard.MarketTick
             * @instance
             */
            MarketTick.prototype.momentum = 0;

            /**
             * Creates a new MarketTick instance using the specified properties.
             * @function create
             * @memberof datastorm.dashboard.MarketTick
             * @static
             * @param {datastorm.dashboard.IMarketTick=} [properties] Properties to set
             * @returns {datastorm.dashboard.MarketTick} MarketTick instance
             */
            MarketTick.create = function create(properties) {
                return new MarketTick(properties);
            };

            /**
             * Encodes the specified MarketTick message. Does not implicitly {@link datastorm.dashboard.MarketTick.verify|verify} messages.
             * @function encode
             * @memberof datastorm.dashboard.MarketTick
             * @static
             * @param {datastorm.dashboard.IMarketTick} message MarketTick message or plain object to encode
             * @param {$protobuf.Writer} [writer] Writer to encode to
             * @returns {$protobuf.Writer} Writer
             */
            MarketTick.encode = function encode(message, writer) {
                if (!writer)
                    writer = $Writer.create();
                if (message.symbol != null && Object.hasOwnProperty.call(message, "symbol"))
                    writer.uint32(/* id 1, wireType 2 =*/10).string(message.symbol);
                if (message.price != null && Object.hasOwnProperty.call(message, "price"))
                    writer.uint32(/* id 2, wireType 1 =*/17).double(message.price);
                if (message.volume != null && Object.hasOwnProperty.call(message, "volume"))
                    writer.uint32(/* id 3, wireType 1 =*/25).double(message.volume);
                if (message.timestamp != null && Object.hasOwnProperty.call(message, "timestamp"))
                    writer.uint32(/* id 4, wireType 0 =*/32).int64(message.timestamp);
                if (message.momentum != null && Object.hasOwnProperty.call(message, "momentum"))
                    writer.uint32(/* id 5, wireType 1 =*/41).double(message.momentum);
                return writer;
            };

            /**
             * Encodes the specified MarketTick message, length delimited. Does not implicitly {@link datastorm.dashboard.MarketTick.verify|verify} messages.
             * @function encodeDelimited
             * @memberof datastorm.dashboard.MarketTick
             * @static
             * @param {datastorm.dashboard.IMarketTick} message MarketTick message or plain object to encode
             * @param {$protobuf.Writer} [writer] Writer to encode to
             * @returns {$protobuf.Writer} Writer
             */
            MarketTick.encodeDelimited = function encodeDelimited(message, writer) {
                return this.encode(message, writer).ldelim();
            };

            /**
             * Decodes a MarketTick message from the specified reader or buffer.
             * @function decode
             * @memberof datastorm.dashboard.MarketTick
             * @static
             * @param {$protobuf.Reader|Uint8Array} reader Reader or buffer to decode from
             * @param {number} [length] Message length if known beforehand
             * @returns {datastorm.dashboard.MarketTick} MarketTick
             * @throws {Error} If the payload is not a reader or valid buffer
             * @throws {$protobuf.util.ProtocolError} If required fields are missing
             */
            MarketTick.decode = function decode(reader, length, error) {
                if (!(reader instanceof $Reader))
                    reader = $Reader.create(reader);
                var end = length === undefined ? reader.len : reader.pos + length, message = new $root.datastorm.dashboard.MarketTick();
                while (reader.pos < end) {
                    var tag = reader.uint32();
                    if (tag === error)
                        break;
                    switch (tag >>> 3) {
                    case 1: {
                            message.symbol = reader.string();
                            break;
                        }
                    case 2: {
                            message.price = reader.double();
                            break;
                        }
                    case 3: {
                            message.volume = reader.double();
                            break;
                        }
                    case 4: {
                            message.timestamp = reader.int64();
                            break;
                        }
                    case 5: {
                            message.momentum = reader.double();
                            break;
                        }
                    default:
                        reader.skipType(tag & 7);
                        break;
                    }
                }
                return message;
            };

            /**
             * Decodes a MarketTick message from the specified reader or buffer, length delimited.
             * @function decodeDelimited
             * @memberof datastorm.dashboard.MarketTick
             * @static
             * @param {$protobuf.Reader|Uint8Array} reader Reader or buffer to decode from
             * @returns {datastorm.dashboard.MarketTick} MarketTick
             * @throws {Error} If the payload is not a reader or valid buffer
             * @throws {$protobuf.util.ProtocolError} If required fields are missing
             */
            MarketTick.decodeDelimited = function decodeDelimited(reader) {
                if (!(reader instanceof $Reader))
                    reader = new $Reader(reader);
                return this.decode(reader, reader.uint32());
            };

            /**
             * Verifies a MarketTick message.
             * @function verify
             * @memberof datastorm.dashboard.MarketTick
             * @static
             * @param {Object.<string,*>} message Plain object to verify
             * @returns {string|null} `null` if valid, otherwise the reason why it is not
             */
            MarketTick.verify = function verify(message) {
                if (typeof message !== "object" || message === null)
                    return "object expected";
                if (message.symbol != null && message.hasOwnProperty("symbol"))
                    if (!$util.isString(message.symbol))
                        return "symbol: string expected";
                if (message.price != null && message.hasOwnProperty("price"))
                    if (typeof message.price !== "number")
                        return "price: number expected";
                if (message.volume != null && message.hasOwnProperty("volume"))
                    if (typeof message.volume !== "number")
                        return "volume: number expected";
                if (message.timestamp != null && message.hasOwnProperty("timestamp"))
                    if (!$util.isInteger(message.timestamp) && !(message.timestamp && $util.isInteger(message.timestamp.low) && $util.isInteger(message.timestamp.high)))
                        return "timestamp: integer|Long expected";
                if (message.momentum != null && message.hasOwnProperty("momentum"))
                    if (typeof message.momentum !== "number")
                        return "momentum: number expected";
                return null;
            };

            /**
             * Creates a MarketTick message from a plain object. Also converts values to their respective internal types.
             * @function fromObject
             * @memberof datastorm.dashboard.MarketTick
             * @static
             * @param {Object.<string,*>} object Plain object
             * @returns {datastorm.dashboard.MarketTick} MarketTick
             */
            MarketTick.fromObject = function fromObject(object) {
                if (object instanceof $root.datastorm.dashboard.MarketTick)
                    return object;
                var message = new $root.datastorm.dashboard.MarketTick();
                if (object.symbol != null)
                    message.symbol = String(object.symbol);
                if (object.price != null)
                    message.price = Number(object.price);
                if (object.volume != null)
                    message.volume = Number(object.volume);
                if (object.timestamp != null)
                    if ($util.Long)
                        (message.timestamp = $util.Long.fromValue(object.timestamp)).unsigned = false;
                    else if (typeof object.timestamp === "string")
                        message.timestamp = parseInt(object.timestamp, 10);
                    else if (typeof object.timestamp === "number")
                        message.timestamp = object.timestamp;
                    else if (typeof object.timestamp === "object")
                        message.timestamp = new $util.LongBits(object.timestamp.low >>> 0, object.timestamp.high >>> 0).toNumber();
                if (object.momentum != null)
                    message.momentum = Number(object.momentum);
                return message;
            };

            /**
             * Creates a plain object from a MarketTick message. Also converts values to other types if specified.
             * @function toObject
             * @memberof datastorm.dashboard.MarketTick
             * @static
             * @param {datastorm.dashboard.MarketTick} message MarketTick
             * @param {$protobuf.IConversionOptions} [options] Conversion options
             * @returns {Object.<string,*>} Plain object
             */
            MarketTick.toObject = function toObject(message, options) {
                if (!options)
                    options = {};
                var object = {};
                if (options.defaults) {
                    object.symbol = "";
                    object.price = 0;
                    object.volume = 0;
                    if ($util.Long) {
                        var long = new $util.Long(0, 0, false);
                        object.timestamp = options.longs === String ? long.toString() : options.longs === Number ? long.toNumber() : long;
                    } else
                        object.timestamp = options.longs === String ? "0" : 0;
                    object.momentum = 0;
                }
                if (message.symbol != null && message.hasOwnProperty("symbol"))
                    object.symbol = message.symbol;
                if (message.price != null && message.hasOwnProperty("price"))
                    object.price = options.json && !isFinite(message.price) ? String(message.price) : message.price;
                if (message.volume != null && message.hasOwnProperty("volume"))
                    object.volume = options.json && !isFinite(message.volume) ? String(message.volume) : message.volume;
                if (message.timestamp != null && message.hasOwnProperty("timestamp"))
                    if (typeof message.timestamp === "number")
                        object.timestamp = options.longs === String ? String(message.timestamp) : message.timestamp;
                    else
                        object.timestamp = options.longs === String ? $util.Long.prototype.toString.call(message.timestamp) : options.longs === Number ? new $util.LongBits(message.timestamp.low >>> 0, message.timestamp.high >>> 0).toNumber() : message.timestamp;
                if (message.momentum != null && message.hasOwnProperty("momentum"))
                    object.momentum = options.json && !isFinite(message.momentum) ? String(message.momentum) : message.momentum;
                return object;
            };

            /**
             * Converts this MarketTick to JSON.
             * @function toJSON
             * @memberof datastorm.dashboard.MarketTick
             * @instance
             * @returns {Object.<string,*>} JSON object
             */
            MarketTick.prototype.toJSON = function toJSON() {
                return this.constructor.toObject(this, $protobuf.util.toJSONOptions);
            };

            /**
             * Gets the default type url for MarketTick
             * @function getTypeUrl
             * @memberof datastorm.dashboard.MarketTick
             * @static
             * @param {string} [typeUrlPrefix] your custom typeUrlPrefix(default "type.googleapis.com")
             * @returns {string} The default type url
             */
            MarketTick.getTypeUrl = function getTypeUrl(typeUrlPrefix) {
                if (typeUrlPrefix === undefined) {
                    typeUrlPrefix = "type.googleapis.com";
                }
                return typeUrlPrefix + "/datastorm.dashboard.MarketTick";
            };

            return MarketTick;
        })();

        dashboard.SystemHealth = (function() {

            /**
             * Properties of a SystemHealth.
             * @memberof datastorm.dashboard
             * @interface ISystemHealth
             * @property {string|null} [serviceId] SystemHealth serviceId
             * @property {number|null} [cpuUsage] SystemHealth cpuUsage
             * @property {number|null} [ramUsage] SystemHealth ramUsage
             * @property {string|null} [status] SystemHealth status
             * @property {number|Long|null} [timestamp] SystemHealth timestamp
             * @property {number|null} [msgQueueDepth] SystemHealth msgQueueDepth
             */

            /**
             * Constructs a new SystemHealth.
             * @memberof datastorm.dashboard
             * @classdesc Represents a SystemHealth.
             * @implements ISystemHealth
             * @constructor
             * @param {datastorm.dashboard.ISystemHealth=} [properties] Properties to set
             */
            function SystemHealth(properties) {
                if (properties)
                    for (var keys = Object.keys(properties), i = 0; i < keys.length; ++i)
                        if (properties[keys[i]] != null)
                            this[keys[i]] = properties[keys[i]];
            }

            /**
             * SystemHealth serviceId.
             * @member {string} serviceId
             * @memberof datastorm.dashboard.SystemHealth
             * @instance
             */
            SystemHealth.prototype.serviceId = "";

            /**
             * SystemHealth cpuUsage.
             * @member {number} cpuUsage
             * @memberof datastorm.dashboard.SystemHealth
             * @instance
             */
            SystemHealth.prototype.cpuUsage = 0;

            /**
             * SystemHealth ramUsage.
             * @member {number} ramUsage
             * @memberof datastorm.dashboard.SystemHealth
             * @instance
             */
            SystemHealth.prototype.ramUsage = 0;

            /**
             * SystemHealth status.
             * @member {string} status
             * @memberof datastorm.dashboard.SystemHealth
             * @instance
             */
            SystemHealth.prototype.status = "";

            /**
             * SystemHealth timestamp.
             * @member {number|Long} timestamp
             * @memberof datastorm.dashboard.SystemHealth
             * @instance
             */
            SystemHealth.prototype.timestamp = $util.Long ? $util.Long.fromBits(0,0,false) : 0;

            /**
             * SystemHealth msgQueueDepth.
             * @member {number} msgQueueDepth
             * @memberof datastorm.dashboard.SystemHealth
             * @instance
             */
            SystemHealth.prototype.msgQueueDepth = 0;

            /**
             * Creates a new SystemHealth instance using the specified properties.
             * @function create
             * @memberof datastorm.dashboard.SystemHealth
             * @static
             * @param {datastorm.dashboard.ISystemHealth=} [properties] Properties to set
             * @returns {datastorm.dashboard.SystemHealth} SystemHealth instance
             */
            SystemHealth.create = function create(properties) {
                return new SystemHealth(properties);
            };

            /**
             * Encodes the specified SystemHealth message. Does not implicitly {@link datastorm.dashboard.SystemHealth.verify|verify} messages.
             * @function encode
             * @memberof datastorm.dashboard.SystemHealth
             * @static
             * @param {datastorm.dashboard.ISystemHealth} message SystemHealth message or plain object to encode
             * @param {$protobuf.Writer} [writer] Writer to encode to
             * @returns {$protobuf.Writer} Writer
             */
            SystemHealth.encode = function encode(message, writer) {
                if (!writer)
                    writer = $Writer.create();
                if (message.serviceId != null && Object.hasOwnProperty.call(message, "serviceId"))
                    writer.uint32(/* id 1, wireType 2 =*/10).string(message.serviceId);
                if (message.cpuUsage != null && Object.hasOwnProperty.call(message, "cpuUsage"))
                    writer.uint32(/* id 2, wireType 1 =*/17).double(message.cpuUsage);
                if (message.ramUsage != null && Object.hasOwnProperty.call(message, "ramUsage"))
                    writer.uint32(/* id 3, wireType 1 =*/25).double(message.ramUsage);
                if (message.status != null && Object.hasOwnProperty.call(message, "status"))
                    writer.uint32(/* id 4, wireType 2 =*/34).string(message.status);
                if (message.timestamp != null && Object.hasOwnProperty.call(message, "timestamp"))
                    writer.uint32(/* id 5, wireType 0 =*/40).int64(message.timestamp);
                if (message.msgQueueDepth != null && Object.hasOwnProperty.call(message, "msgQueueDepth"))
                    writer.uint32(/* id 6, wireType 0 =*/48).int32(message.msgQueueDepth);
                return writer;
            };

            /**
             * Encodes the specified SystemHealth message, length delimited. Does not implicitly {@link datastorm.dashboard.SystemHealth.verify|verify} messages.
             * @function encodeDelimited
             * @memberof datastorm.dashboard.SystemHealth
             * @static
             * @param {datastorm.dashboard.ISystemHealth} message SystemHealth message or plain object to encode
             * @param {$protobuf.Writer} [writer] Writer to encode to
             * @returns {$protobuf.Writer} Writer
             */
            SystemHealth.encodeDelimited = function encodeDelimited(message, writer) {
                return this.encode(message, writer).ldelim();
            };

            /**
             * Decodes a SystemHealth message from the specified reader or buffer.
             * @function decode
             * @memberof datastorm.dashboard.SystemHealth
             * @static
             * @param {$protobuf.Reader|Uint8Array} reader Reader or buffer to decode from
             * @param {number} [length] Message length if known beforehand
             * @returns {datastorm.dashboard.SystemHealth} SystemHealth
             * @throws {Error} If the payload is not a reader or valid buffer
             * @throws {$protobuf.util.ProtocolError} If required fields are missing
             */
            SystemHealth.decode = function decode(reader, length, error) {
                if (!(reader instanceof $Reader))
                    reader = $Reader.create(reader);
                var end = length === undefined ? reader.len : reader.pos + length, message = new $root.datastorm.dashboard.SystemHealth();
                while (reader.pos < end) {
                    var tag = reader.uint32();
                    if (tag === error)
                        break;
                    switch (tag >>> 3) {
                    case 1: {
                            message.serviceId = reader.string();
                            break;
                        }
                    case 2: {
                            message.cpuUsage = reader.double();
                            break;
                        }
                    case 3: {
                            message.ramUsage = reader.double();
                            break;
                        }
                    case 4: {
                            message.status = reader.string();
                            break;
                        }
                    case 5: {
                            message.timestamp = reader.int64();
                            break;
                        }
                    case 6: {
                            message.msgQueueDepth = reader.int32();
                            break;
                        }
                    default:
                        reader.skipType(tag & 7);
                        break;
                    }
                }
                return message;
            };

            /**
             * Decodes a SystemHealth message from the specified reader or buffer, length delimited.
             * @function decodeDelimited
             * @memberof datastorm.dashboard.SystemHealth
             * @static
             * @param {$protobuf.Reader|Uint8Array} reader Reader or buffer to decode from
             * @returns {datastorm.dashboard.SystemHealth} SystemHealth
             * @throws {Error} If the payload is not a reader or valid buffer
             * @throws {$protobuf.util.ProtocolError} If required fields are missing
             */
            SystemHealth.decodeDelimited = function decodeDelimited(reader) {
                if (!(reader instanceof $Reader))
                    reader = new $Reader(reader);
                return this.decode(reader, reader.uint32());
            };

            /**
             * Verifies a SystemHealth message.
             * @function verify
             * @memberof datastorm.dashboard.SystemHealth
             * @static
             * @param {Object.<string,*>} message Plain object to verify
             * @returns {string|null} `null` if valid, otherwise the reason why it is not
             */
            SystemHealth.verify = function verify(message) {
                if (typeof message !== "object" || message === null)
                    return "object expected";
                if (message.serviceId != null && message.hasOwnProperty("serviceId"))
                    if (!$util.isString(message.serviceId))
                        return "serviceId: string expected";
                if (message.cpuUsage != null && message.hasOwnProperty("cpuUsage"))
                    if (typeof message.cpuUsage !== "number")
                        return "cpuUsage: number expected";
                if (message.ramUsage != null && message.hasOwnProperty("ramUsage"))
                    if (typeof message.ramUsage !== "number")
                        return "ramUsage: number expected";
                if (message.status != null && message.hasOwnProperty("status"))
                    if (!$util.isString(message.status))
                        return "status: string expected";
                if (message.timestamp != null && message.hasOwnProperty("timestamp"))
                    if (!$util.isInteger(message.timestamp) && !(message.timestamp && $util.isInteger(message.timestamp.low) && $util.isInteger(message.timestamp.high)))
                        return "timestamp: integer|Long expected";
                if (message.msgQueueDepth != null && message.hasOwnProperty("msgQueueDepth"))
                    if (!$util.isInteger(message.msgQueueDepth))
                        return "msgQueueDepth: integer expected";
                return null;
            };

            /**
             * Creates a SystemHealth message from a plain object. Also converts values to their respective internal types.
             * @function fromObject
             * @memberof datastorm.dashboard.SystemHealth
             * @static
             * @param {Object.<string,*>} object Plain object
             * @returns {datastorm.dashboard.SystemHealth} SystemHealth
             */
            SystemHealth.fromObject = function fromObject(object) {
                if (object instanceof $root.datastorm.dashboard.SystemHealth)
                    return object;
                var message = new $root.datastorm.dashboard.SystemHealth();
                if (object.serviceId != null)
                    message.serviceId = String(object.serviceId);
                if (object.cpuUsage != null)
                    message.cpuUsage = Number(object.cpuUsage);
                if (object.ramUsage != null)
                    message.ramUsage = Number(object.ramUsage);
                if (object.status != null)
                    message.status = String(object.status);
                if (object.timestamp != null)
                    if ($util.Long)
                        (message.timestamp = $util.Long.fromValue(object.timestamp)).unsigned = false;
                    else if (typeof object.timestamp === "string")
                        message.timestamp = parseInt(object.timestamp, 10);
                    else if (typeof object.timestamp === "number")
                        message.timestamp = object.timestamp;
                    else if (typeof object.timestamp === "object")
                        message.timestamp = new $util.LongBits(object.timestamp.low >>> 0, object.timestamp.high >>> 0).toNumber();
                if (object.msgQueueDepth != null)
                    message.msgQueueDepth = object.msgQueueDepth | 0;
                return message;
            };

            /**
             * Creates a plain object from a SystemHealth message. Also converts values to other types if specified.
             * @function toObject
             * @memberof datastorm.dashboard.SystemHealth
             * @static
             * @param {datastorm.dashboard.SystemHealth} message SystemHealth
             * @param {$protobuf.IConversionOptions} [options] Conversion options
             * @returns {Object.<string,*>} Plain object
             */
            SystemHealth.toObject = function toObject(message, options) {
                if (!options)
                    options = {};
                var object = {};
                if (options.defaults) {
                    object.serviceId = "";
                    object.cpuUsage = 0;
                    object.ramUsage = 0;
                    object.status = "";
                    if ($util.Long) {
                        var long = new $util.Long(0, 0, false);
                        object.timestamp = options.longs === String ? long.toString() : options.longs === Number ? long.toNumber() : long;
                    } else
                        object.timestamp = options.longs === String ? "0" : 0;
                    object.msgQueueDepth = 0;
                }
                if (message.serviceId != null && message.hasOwnProperty("serviceId"))
                    object.serviceId = message.serviceId;
                if (message.cpuUsage != null && message.hasOwnProperty("cpuUsage"))
                    object.cpuUsage = options.json && !isFinite(message.cpuUsage) ? String(message.cpuUsage) : message.cpuUsage;
                if (message.ramUsage != null && message.hasOwnProperty("ramUsage"))
                    object.ramUsage = options.json && !isFinite(message.ramUsage) ? String(message.ramUsage) : message.ramUsage;
                if (message.status != null && message.hasOwnProperty("status"))
                    object.status = message.status;
                if (message.timestamp != null && message.hasOwnProperty("timestamp"))
                    if (typeof message.timestamp === "number")
                        object.timestamp = options.longs === String ? String(message.timestamp) : message.timestamp;
                    else
                        object.timestamp = options.longs === String ? $util.Long.prototype.toString.call(message.timestamp) : options.longs === Number ? new $util.LongBits(message.timestamp.low >>> 0, message.timestamp.high >>> 0).toNumber() : message.timestamp;
                if (message.msgQueueDepth != null && message.hasOwnProperty("msgQueueDepth"))
                    object.msgQueueDepth = message.msgQueueDepth;
                return object;
            };

            /**
             * Converts this SystemHealth to JSON.
             * @function toJSON
             * @memberof datastorm.dashboard.SystemHealth
             * @instance
             * @returns {Object.<string,*>} JSON object
             */
            SystemHealth.prototype.toJSON = function toJSON() {
                return this.constructor.toObject(this, $protobuf.util.toJSONOptions);
            };

            /**
             * Gets the default type url for SystemHealth
             * @function getTypeUrl
             * @memberof datastorm.dashboard.SystemHealth
             * @static
             * @param {string} [typeUrlPrefix] your custom typeUrlPrefix(default "type.googleapis.com")
             * @returns {string} The default type url
             */
            SystemHealth.getTypeUrl = function getTypeUrl(typeUrlPrefix) {
                if (typeUrlPrefix === undefined) {
                    typeUrlPrefix = "type.googleapis.com";
                }
                return typeUrlPrefix + "/datastorm.dashboard.SystemHealth";
            };

            return SystemHealth;
        })();

        dashboard.ForecastUpdate = (function() {

            /**
             * Properties of a ForecastUpdate.
             * @memberof datastorm.dashboard
             * @interface IForecastUpdate
             * @property {string|null} [symbol] ForecastUpdate symbol
             * @property {number|null} [predictedPrice] ForecastUpdate predictedPrice
             * @property {number|null} [confidenceScore] ForecastUpdate confidenceScore
             * @property {string|null} [trendDirection] ForecastUpdate trendDirection
             * @property {string|null} [reasoningSummary] ForecastUpdate reasoningSummary
             * @property {number|Long|null} [targetTimestamp] ForecastUpdate targetTimestamp
             */

            /**
             * Constructs a new ForecastUpdate.
             * @memberof datastorm.dashboard
             * @classdesc Represents a ForecastUpdate.
             * @implements IForecastUpdate
             * @constructor
             * @param {datastorm.dashboard.IForecastUpdate=} [properties] Properties to set
             */
            function ForecastUpdate(properties) {
                if (properties)
                    for (var keys = Object.keys(properties), i = 0; i < keys.length; ++i)
                        if (properties[keys[i]] != null)
                            this[keys[i]] = properties[keys[i]];
            }

            /**
             * ForecastUpdate symbol.
             * @member {string} symbol
             * @memberof datastorm.dashboard.ForecastUpdate
             * @instance
             */
            ForecastUpdate.prototype.symbol = "";

            /**
             * ForecastUpdate predictedPrice.
             * @member {number} predictedPrice
             * @memberof datastorm.dashboard.ForecastUpdate
             * @instance
             */
            ForecastUpdate.prototype.predictedPrice = 0;

            /**
             * ForecastUpdate confidenceScore.
             * @member {number} confidenceScore
             * @memberof datastorm.dashboard.ForecastUpdate
             * @instance
             */
            ForecastUpdate.prototype.confidenceScore = 0;

            /**
             * ForecastUpdate trendDirection.
             * @member {string} trendDirection
             * @memberof datastorm.dashboard.ForecastUpdate
             * @instance
             */
            ForecastUpdate.prototype.trendDirection = "";

            /**
             * ForecastUpdate reasoningSummary.
             * @member {string} reasoningSummary
             * @memberof datastorm.dashboard.ForecastUpdate
             * @instance
             */
            ForecastUpdate.prototype.reasoningSummary = "";

            /**
             * ForecastUpdate targetTimestamp.
             * @member {number|Long} targetTimestamp
             * @memberof datastorm.dashboard.ForecastUpdate
             * @instance
             */
            ForecastUpdate.prototype.targetTimestamp = $util.Long ? $util.Long.fromBits(0,0,false) : 0;

            /**
             * Creates a new ForecastUpdate instance using the specified properties.
             * @function create
             * @memberof datastorm.dashboard.ForecastUpdate
             * @static
             * @param {datastorm.dashboard.IForecastUpdate=} [properties] Properties to set
             * @returns {datastorm.dashboard.ForecastUpdate} ForecastUpdate instance
             */
            ForecastUpdate.create = function create(properties) {
                return new ForecastUpdate(properties);
            };

            /**
             * Encodes the specified ForecastUpdate message. Does not implicitly {@link datastorm.dashboard.ForecastUpdate.verify|verify} messages.
             * @function encode
             * @memberof datastorm.dashboard.ForecastUpdate
             * @static
             * @param {datastorm.dashboard.IForecastUpdate} message ForecastUpdate message or plain object to encode
             * @param {$protobuf.Writer} [writer] Writer to encode to
             * @returns {$protobuf.Writer} Writer
             */
            ForecastUpdate.encode = function encode(message, writer) {
                if (!writer)
                    writer = $Writer.create();
                if (message.symbol != null && Object.hasOwnProperty.call(message, "symbol"))
                    writer.uint32(/* id 1, wireType 2 =*/10).string(message.symbol);
                if (message.predictedPrice != null && Object.hasOwnProperty.call(message, "predictedPrice"))
                    writer.uint32(/* id 2, wireType 1 =*/17).double(message.predictedPrice);
                if (message.confidenceScore != null && Object.hasOwnProperty.call(message, "confidenceScore"))
                    writer.uint32(/* id 3, wireType 1 =*/25).double(message.confidenceScore);
                if (message.trendDirection != null && Object.hasOwnProperty.call(message, "trendDirection"))
                    writer.uint32(/* id 4, wireType 2 =*/34).string(message.trendDirection);
                if (message.reasoningSummary != null && Object.hasOwnProperty.call(message, "reasoningSummary"))
                    writer.uint32(/* id 5, wireType 2 =*/42).string(message.reasoningSummary);
                if (message.targetTimestamp != null && Object.hasOwnProperty.call(message, "targetTimestamp"))
                    writer.uint32(/* id 6, wireType 0 =*/48).int64(message.targetTimestamp);
                return writer;
            };

            /**
             * Encodes the specified ForecastUpdate message, length delimited. Does not implicitly {@link datastorm.dashboard.ForecastUpdate.verify|verify} messages.
             * @function encodeDelimited
             * @memberof datastorm.dashboard.ForecastUpdate
             * @static
             * @param {datastorm.dashboard.IForecastUpdate} message ForecastUpdate message or plain object to encode
             * @param {$protobuf.Writer} [writer] Writer to encode to
             * @returns {$protobuf.Writer} Writer
             */
            ForecastUpdate.encodeDelimited = function encodeDelimited(message, writer) {
                return this.encode(message, writer).ldelim();
            };

            /**
             * Decodes a ForecastUpdate message from the specified reader or buffer.
             * @function decode
             * @memberof datastorm.dashboard.ForecastUpdate
             * @static
             * @param {$protobuf.Reader|Uint8Array} reader Reader or buffer to decode from
             * @param {number} [length] Message length if known beforehand
             * @returns {datastorm.dashboard.ForecastUpdate} ForecastUpdate
             * @throws {Error} If the payload is not a reader or valid buffer
             * @throws {$protobuf.util.ProtocolError} If required fields are missing
             */
            ForecastUpdate.decode = function decode(reader, length, error) {
                if (!(reader instanceof $Reader))
                    reader = $Reader.create(reader);
                var end = length === undefined ? reader.len : reader.pos + length, message = new $root.datastorm.dashboard.ForecastUpdate();
                while (reader.pos < end) {
                    var tag = reader.uint32();
                    if (tag === error)
                        break;
                    switch (tag >>> 3) {
                    case 1: {
                            message.symbol = reader.string();
                            break;
                        }
                    case 2: {
                            message.predictedPrice = reader.double();
                            break;
                        }
                    case 3: {
                            message.confidenceScore = reader.double();
                            break;
                        }
                    case 4: {
                            message.trendDirection = reader.string();
                            break;
                        }
                    case 5: {
                            message.reasoningSummary = reader.string();
                            break;
                        }
                    case 6: {
                            message.targetTimestamp = reader.int64();
                            break;
                        }
                    default:
                        reader.skipType(tag & 7);
                        break;
                    }
                }
                return message;
            };

            /**
             * Decodes a ForecastUpdate message from the specified reader or buffer, length delimited.
             * @function decodeDelimited
             * @memberof datastorm.dashboard.ForecastUpdate
             * @static
             * @param {$protobuf.Reader|Uint8Array} reader Reader or buffer to decode from
             * @returns {datastorm.dashboard.ForecastUpdate} ForecastUpdate
             * @throws {Error} If the payload is not a reader or valid buffer
             * @throws {$protobuf.util.ProtocolError} If required fields are missing
             */
            ForecastUpdate.decodeDelimited = function decodeDelimited(reader) {
                if (!(reader instanceof $Reader))
                    reader = new $Reader(reader);
                return this.decode(reader, reader.uint32());
            };

            /**
             * Verifies a ForecastUpdate message.
             * @function verify
             * @memberof datastorm.dashboard.ForecastUpdate
             * @static
             * @param {Object.<string,*>} message Plain object to verify
             * @returns {string|null} `null` if valid, otherwise the reason why it is not
             */
            ForecastUpdate.verify = function verify(message) {
                if (typeof message !== "object" || message === null)
                    return "object expected";
                if (message.symbol != null && message.hasOwnProperty("symbol"))
                    if (!$util.isString(message.symbol))
                        return "symbol: string expected";
                if (message.predictedPrice != null && message.hasOwnProperty("predictedPrice"))
                    if (typeof message.predictedPrice !== "number")
                        return "predictedPrice: number expected";
                if (message.confidenceScore != null && message.hasOwnProperty("confidenceScore"))
                    if (typeof message.confidenceScore !== "number")
                        return "confidenceScore: number expected";
                if (message.trendDirection != null && message.hasOwnProperty("trendDirection"))
                    if (!$util.isString(message.trendDirection))
                        return "trendDirection: string expected";
                if (message.reasoningSummary != null && message.hasOwnProperty("reasoningSummary"))
                    if (!$util.isString(message.reasoningSummary))
                        return "reasoningSummary: string expected";
                if (message.targetTimestamp != null && message.hasOwnProperty("targetTimestamp"))
                    if (!$util.isInteger(message.targetTimestamp) && !(message.targetTimestamp && $util.isInteger(message.targetTimestamp.low) && $util.isInteger(message.targetTimestamp.high)))
                        return "targetTimestamp: integer|Long expected";
                return null;
            };

            /**
             * Creates a ForecastUpdate message from a plain object. Also converts values to their respective internal types.
             * @function fromObject
             * @memberof datastorm.dashboard.ForecastUpdate
             * @static
             * @param {Object.<string,*>} object Plain object
             * @returns {datastorm.dashboard.ForecastUpdate} ForecastUpdate
             */
            ForecastUpdate.fromObject = function fromObject(object) {
                if (object instanceof $root.datastorm.dashboard.ForecastUpdate)
                    return object;
                var message = new $root.datastorm.dashboard.ForecastUpdate();
                if (object.symbol != null)
                    message.symbol = String(object.symbol);
                if (object.predictedPrice != null)
                    message.predictedPrice = Number(object.predictedPrice);
                if (object.confidenceScore != null)
                    message.confidenceScore = Number(object.confidenceScore);
                if (object.trendDirection != null)
                    message.trendDirection = String(object.trendDirection);
                if (object.reasoningSummary != null)
                    message.reasoningSummary = String(object.reasoningSummary);
                if (object.targetTimestamp != null)
                    if ($util.Long)
                        (message.targetTimestamp = $util.Long.fromValue(object.targetTimestamp)).unsigned = false;
                    else if (typeof object.targetTimestamp === "string")
                        message.targetTimestamp = parseInt(object.targetTimestamp, 10);
                    else if (typeof object.targetTimestamp === "number")
                        message.targetTimestamp = object.targetTimestamp;
                    else if (typeof object.targetTimestamp === "object")
                        message.targetTimestamp = new $util.LongBits(object.targetTimestamp.low >>> 0, object.targetTimestamp.high >>> 0).toNumber();
                return message;
            };

            /**
             * Creates a plain object from a ForecastUpdate message. Also converts values to other types if specified.
             * @function toObject
             * @memberof datastorm.dashboard.ForecastUpdate
             * @static
             * @param {datastorm.dashboard.ForecastUpdate} message ForecastUpdate
             * @param {$protobuf.IConversionOptions} [options] Conversion options
             * @returns {Object.<string,*>} Plain object
             */
            ForecastUpdate.toObject = function toObject(message, options) {
                if (!options)
                    options = {};
                var object = {};
                if (options.defaults) {
                    object.symbol = "";
                    object.predictedPrice = 0;
                    object.confidenceScore = 0;
                    object.trendDirection = "";
                    object.reasoningSummary = "";
                    if ($util.Long) {
                        var long = new $util.Long(0, 0, false);
                        object.targetTimestamp = options.longs === String ? long.toString() : options.longs === Number ? long.toNumber() : long;
                    } else
                        object.targetTimestamp = options.longs === String ? "0" : 0;
                }
                if (message.symbol != null && message.hasOwnProperty("symbol"))
                    object.symbol = message.symbol;
                if (message.predictedPrice != null && message.hasOwnProperty("predictedPrice"))
                    object.predictedPrice = options.json && !isFinite(message.predictedPrice) ? String(message.predictedPrice) : message.predictedPrice;
                if (message.confidenceScore != null && message.hasOwnProperty("confidenceScore"))
                    object.confidenceScore = options.json && !isFinite(message.confidenceScore) ? String(message.confidenceScore) : message.confidenceScore;
                if (message.trendDirection != null && message.hasOwnProperty("trendDirection"))
                    object.trendDirection = message.trendDirection;
                if (message.reasoningSummary != null && message.hasOwnProperty("reasoningSummary"))
                    object.reasoningSummary = message.reasoningSummary;
                if (message.targetTimestamp != null && message.hasOwnProperty("targetTimestamp"))
                    if (typeof message.targetTimestamp === "number")
                        object.targetTimestamp = options.longs === String ? String(message.targetTimestamp) : message.targetTimestamp;
                    else
                        object.targetTimestamp = options.longs === String ? $util.Long.prototype.toString.call(message.targetTimestamp) : options.longs === Number ? new $util.LongBits(message.targetTimestamp.low >>> 0, message.targetTimestamp.high >>> 0).toNumber() : message.targetTimestamp;
                return object;
            };

            /**
             * Converts this ForecastUpdate to JSON.
             * @function toJSON
             * @memberof datastorm.dashboard.ForecastUpdate
             * @instance
             * @returns {Object.<string,*>} JSON object
             */
            ForecastUpdate.prototype.toJSON = function toJSON() {
                return this.constructor.toObject(this, $protobuf.util.toJSONOptions);
            };

            /**
             * Gets the default type url for ForecastUpdate
             * @function getTypeUrl
             * @memberof datastorm.dashboard.ForecastUpdate
             * @static
             * @param {string} [typeUrlPrefix] your custom typeUrlPrefix(default "type.googleapis.com")
             * @returns {string} The default type url
             */
            ForecastUpdate.getTypeUrl = function getTypeUrl(typeUrlPrefix) {
                if (typeUrlPrefix === undefined) {
                    typeUrlPrefix = "type.googleapis.com";
                }
                return typeUrlPrefix + "/datastorm.dashboard.ForecastUpdate";
            };

            return ForecastUpdate;
        })();

        dashboard.DashboardEvent = (function() {

            /**
             * Properties of a DashboardEvent.
             * @memberof datastorm.dashboard
             * @interface IDashboardEvent
             * @property {datastorm.dashboard.IMarketTick|null} [marketTick] DashboardEvent marketTick
             * @property {datastorm.dashboard.ISystemHealth|null} [systemHealth] DashboardEvent systemHealth
             * @property {datastorm.dashboard.IForecastUpdate|null} [forecastUpdate] DashboardEvent forecastUpdate
             */

            /**
             * Constructs a new DashboardEvent.
             * @memberof datastorm.dashboard
             * @classdesc Represents a DashboardEvent.
             * @implements IDashboardEvent
             * @constructor
             * @param {datastorm.dashboard.IDashboardEvent=} [properties] Properties to set
             */
            function DashboardEvent(properties) {
                if (properties)
                    for (var keys = Object.keys(properties), i = 0; i < keys.length; ++i)
                        if (properties[keys[i]] != null)
                            this[keys[i]] = properties[keys[i]];
            }

            /**
             * DashboardEvent marketTick.
             * @member {datastorm.dashboard.IMarketTick|null|undefined} marketTick
             * @memberof datastorm.dashboard.DashboardEvent
             * @instance
             */
            DashboardEvent.prototype.marketTick = null;

            /**
             * DashboardEvent systemHealth.
             * @member {datastorm.dashboard.ISystemHealth|null|undefined} systemHealth
             * @memberof datastorm.dashboard.DashboardEvent
             * @instance
             */
            DashboardEvent.prototype.systemHealth = null;

            /**
             * DashboardEvent forecastUpdate.
             * @member {datastorm.dashboard.IForecastUpdate|null|undefined} forecastUpdate
             * @memberof datastorm.dashboard.DashboardEvent
             * @instance
             */
            DashboardEvent.prototype.forecastUpdate = null;

            // OneOf field names bound to virtual getters and setters
            var $oneOfFields;

            /**
             * DashboardEvent payload.
             * @member {"marketTick"|"systemHealth"|"forecastUpdate"|undefined} payload
             * @memberof datastorm.dashboard.DashboardEvent
             * @instance
             */
            Object.defineProperty(DashboardEvent.prototype, "payload", {
                get: $util.oneOfGetter($oneOfFields = ["marketTick", "systemHealth", "forecastUpdate"]),
                set: $util.oneOfSetter($oneOfFields)
            });

            /**
             * Creates a new DashboardEvent instance using the specified properties.
             * @function create
             * @memberof datastorm.dashboard.DashboardEvent
             * @static
             * @param {datastorm.dashboard.IDashboardEvent=} [properties] Properties to set
             * @returns {datastorm.dashboard.DashboardEvent} DashboardEvent instance
             */
            DashboardEvent.create = function create(properties) {
                return new DashboardEvent(properties);
            };

            /**
             * Encodes the specified DashboardEvent message. Does not implicitly {@link datastorm.dashboard.DashboardEvent.verify|verify} messages.
             * @function encode
             * @memberof datastorm.dashboard.DashboardEvent
             * @static
             * @param {datastorm.dashboard.IDashboardEvent} message DashboardEvent message or plain object to encode
             * @param {$protobuf.Writer} [writer] Writer to encode to
             * @returns {$protobuf.Writer} Writer
             */
            DashboardEvent.encode = function encode(message, writer) {
                if (!writer)
                    writer = $Writer.create();
                if (message.marketTick != null && Object.hasOwnProperty.call(message, "marketTick"))
                    $root.datastorm.dashboard.MarketTick.encode(message.marketTick, writer.uint32(/* id 1, wireType 2 =*/10).fork()).ldelim();
                if (message.systemHealth != null && Object.hasOwnProperty.call(message, "systemHealth"))
                    $root.datastorm.dashboard.SystemHealth.encode(message.systemHealth, writer.uint32(/* id 2, wireType 2 =*/18).fork()).ldelim();
                if (message.forecastUpdate != null && Object.hasOwnProperty.call(message, "forecastUpdate"))
                    $root.datastorm.dashboard.ForecastUpdate.encode(message.forecastUpdate, writer.uint32(/* id 3, wireType 2 =*/26).fork()).ldelim();
                return writer;
            };

            /**
             * Encodes the specified DashboardEvent message, length delimited. Does not implicitly {@link datastorm.dashboard.DashboardEvent.verify|verify} messages.
             * @function encodeDelimited
             * @memberof datastorm.dashboard.DashboardEvent
             * @static
             * @param {datastorm.dashboard.IDashboardEvent} message DashboardEvent message or plain object to encode
             * @param {$protobuf.Writer} [writer] Writer to encode to
             * @returns {$protobuf.Writer} Writer
             */
            DashboardEvent.encodeDelimited = function encodeDelimited(message, writer) {
                return this.encode(message, writer).ldelim();
            };

            /**
             * Decodes a DashboardEvent message from the specified reader or buffer.
             * @function decode
             * @memberof datastorm.dashboard.DashboardEvent
             * @static
             * @param {$protobuf.Reader|Uint8Array} reader Reader or buffer to decode from
             * @param {number} [length] Message length if known beforehand
             * @returns {datastorm.dashboard.DashboardEvent} DashboardEvent
             * @throws {Error} If the payload is not a reader or valid buffer
             * @throws {$protobuf.util.ProtocolError} If required fields are missing
             */
            DashboardEvent.decode = function decode(reader, length, error) {
                if (!(reader instanceof $Reader))
                    reader = $Reader.create(reader);
                var end = length === undefined ? reader.len : reader.pos + length, message = new $root.datastorm.dashboard.DashboardEvent();
                while (reader.pos < end) {
                    var tag = reader.uint32();
                    if (tag === error)
                        break;
                    switch (tag >>> 3) {
                    case 1: {
                            message.marketTick = $root.datastorm.dashboard.MarketTick.decode(reader, reader.uint32());
                            break;
                        }
                    case 2: {
                            message.systemHealth = $root.datastorm.dashboard.SystemHealth.decode(reader, reader.uint32());
                            break;
                        }
                    case 3: {
                            message.forecastUpdate = $root.datastorm.dashboard.ForecastUpdate.decode(reader, reader.uint32());
                            break;
                        }
                    default:
                        reader.skipType(tag & 7);
                        break;
                    }
                }
                return message;
            };

            /**
             * Decodes a DashboardEvent message from the specified reader or buffer, length delimited.
             * @function decodeDelimited
             * @memberof datastorm.dashboard.DashboardEvent
             * @static
             * @param {$protobuf.Reader|Uint8Array} reader Reader or buffer to decode from
             * @returns {datastorm.dashboard.DashboardEvent} DashboardEvent
             * @throws {Error} If the payload is not a reader or valid buffer
             * @throws {$protobuf.util.ProtocolError} If required fields are missing
             */
            DashboardEvent.decodeDelimited = function decodeDelimited(reader) {
                if (!(reader instanceof $Reader))
                    reader = new $Reader(reader);
                return this.decode(reader, reader.uint32());
            };

            /**
             * Verifies a DashboardEvent message.
             * @function verify
             * @memberof datastorm.dashboard.DashboardEvent
             * @static
             * @param {Object.<string,*>} message Plain object to verify
             * @returns {string|null} `null` if valid, otherwise the reason why it is not
             */
            DashboardEvent.verify = function verify(message) {
                if (typeof message !== "object" || message === null)
                    return "object expected";
                var properties = {};
                if (message.marketTick != null && message.hasOwnProperty("marketTick")) {
                    properties.payload = 1;
                    {
                        var error = $root.datastorm.dashboard.MarketTick.verify(message.marketTick);
                        if (error)
                            return "marketTick." + error;
                    }
                }
                if (message.systemHealth != null && message.hasOwnProperty("systemHealth")) {
                    if (properties.payload === 1)
                        return "payload: multiple values";
                    properties.payload = 1;
                    {
                        var error = $root.datastorm.dashboard.SystemHealth.verify(message.systemHealth);
                        if (error)
                            return "systemHealth." + error;
                    }
                }
                if (message.forecastUpdate != null && message.hasOwnProperty("forecastUpdate")) {
                    if (properties.payload === 1)
                        return "payload: multiple values";
                    properties.payload = 1;
                    {
                        var error = $root.datastorm.dashboard.ForecastUpdate.verify(message.forecastUpdate);
                        if (error)
                            return "forecastUpdate." + error;
                    }
                }
                return null;
            };

            /**
             * Creates a DashboardEvent message from a plain object. Also converts values to their respective internal types.
             * @function fromObject
             * @memberof datastorm.dashboard.DashboardEvent
             * @static
             * @param {Object.<string,*>} object Plain object
             * @returns {datastorm.dashboard.DashboardEvent} DashboardEvent
             */
            DashboardEvent.fromObject = function fromObject(object) {
                if (object instanceof $root.datastorm.dashboard.DashboardEvent)
                    return object;
                var message = new $root.datastorm.dashboard.DashboardEvent();
                if (object.marketTick != null) {
                    if (typeof object.marketTick !== "object")
                        throw TypeError(".datastorm.dashboard.DashboardEvent.marketTick: object expected");
                    message.marketTick = $root.datastorm.dashboard.MarketTick.fromObject(object.marketTick);
                }
                if (object.systemHealth != null) {
                    if (typeof object.systemHealth !== "object")
                        throw TypeError(".datastorm.dashboard.DashboardEvent.systemHealth: object expected");
                    message.systemHealth = $root.datastorm.dashboard.SystemHealth.fromObject(object.systemHealth);
                }
                if (object.forecastUpdate != null) {
                    if (typeof object.forecastUpdate !== "object")
                        throw TypeError(".datastorm.dashboard.DashboardEvent.forecastUpdate: object expected");
                    message.forecastUpdate = $root.datastorm.dashboard.ForecastUpdate.fromObject(object.forecastUpdate);
                }
                return message;
            };

            /**
             * Creates a plain object from a DashboardEvent message. Also converts values to other types if specified.
             * @function toObject
             * @memberof datastorm.dashboard.DashboardEvent
             * @static
             * @param {datastorm.dashboard.DashboardEvent} message DashboardEvent
             * @param {$protobuf.IConversionOptions} [options] Conversion options
             * @returns {Object.<string,*>} Plain object
             */
            DashboardEvent.toObject = function toObject(message, options) {
                if (!options)
                    options = {};
                var object = {};
                if (message.marketTick != null && message.hasOwnProperty("marketTick")) {
                    object.marketTick = $root.datastorm.dashboard.MarketTick.toObject(message.marketTick, options);
                    if (options.oneofs)
                        object.payload = "marketTick";
                }
                if (message.systemHealth != null && message.hasOwnProperty("systemHealth")) {
                    object.systemHealth = $root.datastorm.dashboard.SystemHealth.toObject(message.systemHealth, options);
                    if (options.oneofs)
                        object.payload = "systemHealth";
                }
                if (message.forecastUpdate != null && message.hasOwnProperty("forecastUpdate")) {
                    object.forecastUpdate = $root.datastorm.dashboard.ForecastUpdate.toObject(message.forecastUpdate, options);
                    if (options.oneofs)
                        object.payload = "forecastUpdate";
                }
                return object;
            };

            /**
             * Converts this DashboardEvent to JSON.
             * @function toJSON
             * @memberof datastorm.dashboard.DashboardEvent
             * @instance
             * @returns {Object.<string,*>} JSON object
             */
            DashboardEvent.prototype.toJSON = function toJSON() {
                return this.constructor.toObject(this, $protobuf.util.toJSONOptions);
            };

            /**
             * Gets the default type url for DashboardEvent
             * @function getTypeUrl
             * @memberof datastorm.dashboard.DashboardEvent
             * @static
             * @param {string} [typeUrlPrefix] your custom typeUrlPrefix(default "type.googleapis.com")
             * @returns {string} The default type url
             */
            DashboardEvent.getTypeUrl = function getTypeUrl(typeUrlPrefix) {
                if (typeUrlPrefix === undefined) {
                    typeUrlPrefix = "type.googleapis.com";
                }
                return typeUrlPrefix + "/datastorm.dashboard.DashboardEvent";
            };

            return DashboardEvent;
        })();

        return dashboard;
    })();

    return datastorm;
})();

module.exports = $root;
