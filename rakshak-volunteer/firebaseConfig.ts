// firebaseConfig.ts
import { initializeApp } from "firebase/app";
import { getDatabase } from "firebase/database"; // Add this line

const firebaseConfig = {
  apiKey: "AIzaSyDaeZFZ2iLJn7IYTgcXY79pqvW0nL2P2j4",
  authDomain: "rakshak-09sep.firebaseapp.com",
  databaseURL:
    "https://rakshak-09sep-default-rtdb.asia-southeast1.firebasedatabase.app",
  projectId: "rakshak-09sep",
  storageBucket: "rakshak-09sep.firebasestorage.app",
  messagingSenderId: "1029114409101",
  appId: "1:1029114409101:web:dd8c6f26ba40f3e4f2f2c4",
};

// Initialize Firebase
const app = initializeApp(firebaseConfig);

// Export the database instance
export const db = getDatabase(app);
