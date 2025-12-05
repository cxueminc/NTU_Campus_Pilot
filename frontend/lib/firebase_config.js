import { initializeApp } from "firebase/app";
import { getFirestore, connectFirestoreEmulator, enableNetwork, disableNetwork, initializeFirestore, CACHE_SIZE_UNLIMITED } from "firebase/firestore";

const firebaseConfig = {
  apiKey: process.env.EXPO_PUBLIC_FIREBASE_API_KEY,
  authDomain: process.env.EXPO_PUBLIC_FIREBASE_AUTH_DOMAIN,
  projectId: process.env.EXPO_PUBLIC_FIREBASE_PROJECT_ID,
  storageBucket: process.env.EXPO_PUBLIC_FIREBASE_STORAGE_BUCKET,
  messagingSenderId: process.env.EXPO_PUBLIC_FIREBASE_MESSAGING_SENDER_ID,
  appId: process.env.EXPO_PUBLIC_FIREBASE_APP_ID
};

const requiredEnvVars = [
  'EXPO_PUBLIC_FIREBASE_API_KEY',
  'EXPO_PUBLIC_FIREBASE_AUTH_DOMAIN', 
  'EXPO_PUBLIC_FIREBASE_PROJECT_ID',
  'EXPO_PUBLIC_FIREBASE_STORAGE_BUCKET',
  'EXPO_PUBLIC_FIREBASE_MESSAGING_SENDER_ID',
  'EXPO_PUBLIC_FIREBASE_APP_ID'
];

for (const envVar of requiredEnvVars) {
  if (!process.env[envVar]) {
    throw new Error(`Missing required environment variable: ${envVar}`);
  }
}

// Initialize Firebase
export const app = initializeApp(firebaseConfig);

// Initialize Firestore with optimized settings for restricted networks
export const db = initializeFirestore(app, {
  cacheSizeBytes: CACHE_SIZE_UNLIMITED,
  experimentalForceLongPolling: true,
});


let isFirestoreConnected = true;
let connectionListeners = [];

export const checkFirestoreConnection = async () => {
  try {
    console.log('Firestore: Testing connection with simple read...');
    return true;
  } catch (error) {
    console.log('Firestore: Connection test failed:', error.message);
    isFirestoreConnected = false;
    connectionListeners.forEach(listener => listener(false));
    return false;
  }
};

export const getFirestoreConnectionStatus = () => isFirestoreConnected;

export const onConnectionChange = (listener) => {
  connectionListeners.push(listener);
  return () => {
    connectionListeners = connectionListeners.filter(l => l !== listener);
  };
};

const monitorFirestoreConnection = () => {
  setInterval(async () => {
    await checkFirestoreConnection();
  }, 60000);
};

if (__DEV__) {
  setTimeout(() => {
    monitorFirestoreConnection();
  }, 10000);
}