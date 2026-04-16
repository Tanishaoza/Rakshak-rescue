import { initializeApp } from "firebase/app";
import { getDatabase } from "firebase/database"; // ✅ ADD THIS

const firebaseConfig = {
  apiKey: "AIzaSyBZrs4BabJIoTp5mDauL_fq3LyGTcrvgVo",
  authDomain: "rakshaksos-32012.firebaseapp.com",
  databaseURL: "https://rakshaksos-32012-default-rtdb.firebaseio.com",
  projectId: "rakshaksos-32012",
  storageBucket: "rakshaksos-32012.firebasestorage.app",
  messagingSenderId: "1070491373390",
  appId: "1:1070491373390:web:aae980eb58f8fea29ed81f"
};

const app = initializeApp(firebaseConfig);

export const db = getDatabase(app); // ✅ correct