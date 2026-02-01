'use client';

import { useState } from 'react';
import useWebSocket, { ReadyState } from 'react-use-websocket';
import { FullState } from '../types';

export const useSimulator = () => {
    const [data, setData] = useState<FullState | null>(null);
    const WS_URL = 'ws://localhost:8000/ws';

    const { readyState } = useWebSocket(WS_URL, {
        onOpen: () => console.log('Connected to Simulator'),
        shouldReconnect: () => true,
        onMessage: (event) => {
            try {
                const msg = JSON.parse(event.data);
                if (msg.type === 'initial_state' || msg.type === 'update') {
                    setData(msg.data);
                }
            } catch (e) {
                console.error("Error parsing WS message", e);
            }
        }
    });

    const connectionStatus = {
        [ReadyState.CONNECTING]: 'Connecting',
        [ReadyState.OPEN]: 'Open',
        [ReadyState.CLOSING]: 'Closing',
        [ReadyState.CLOSED]: 'Closed',
        [ReadyState.UNINSTANTIATED]: 'Uninstantiated',
    }[readyState];

    return {
        data,
        status: connectionStatus,
        isConnected: readyState === ReadyState.OPEN
    };
};
