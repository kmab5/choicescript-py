import { useState, useCallback, useRef, useEffect } from "react";

const WS_URL = "ws://localhost:8765";

export function useGameSocket(onMessage) {
    const [connected, setConnected] = useState(false);
    const wsRef = useRef(null);
    const reconnectTimeoutRef = useRef(null);
    const onConnectCallbackRef = useRef(null);

    const connect = useCallback(
        (onConnected) => {
            // Store callback for when connection opens
            onConnectCallbackRef.current = onConnected;

            // Clean up existing connection
            if (wsRef.current) {
                wsRef.current.close();
            }

            const ws = new WebSocket(WS_URL);

            ws.onopen = () => {
                console.log("WebSocket connected");
                setConnected(true);
                // Call the callback if provided
                if (onConnectCallbackRef.current) {
                    onConnectCallbackRef.current();
                    onConnectCallbackRef.current = null;
                }
            };

            ws.onclose = () => {
                console.log("WebSocket disconnected");
                setConnected(false);
            };

            ws.onerror = (error) => {
                console.error("WebSocket error:", error);
                setConnected(false);
            };

            ws.onmessage = (event) => {
                try {
                    const message = JSON.parse(event.data);
                    onMessage(message);
                } catch (e) {
                    console.error("Failed to parse message:", e);
                }
            };

            wsRef.current = ws;
        },
        [onMessage]
    );

    const disconnect = useCallback(() => {
        if (reconnectTimeoutRef.current) {
            clearTimeout(reconnectTimeoutRef.current);
        }
        if (wsRef.current) {
            wsRef.current.close();
            wsRef.current = null;
        }
        setConnected(false);
    }, []);

    const send = useCallback((data) => {
        if (wsRef.current && wsRef.current.readyState === WebSocket.OPEN) {
            wsRef.current.send(JSON.stringify(data));
        } else {
            console.warn("WebSocket not connected, cannot send:", data);
        }
    }, []);

    // Cleanup on unmount
    useEffect(() => {
        return () => {
            disconnect();
        };
    }, [disconnect]);

    return { connected, send, connect, disconnect };
}
