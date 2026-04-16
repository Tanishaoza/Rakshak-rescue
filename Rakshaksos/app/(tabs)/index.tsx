import * as Location from "expo-location";
import { onValue, ref, set } from "firebase/database";
import { useEffect, useRef, useState } from "react";
import {
  ActivityIndicator,
  Animated,
  Linking,
  Platform,
  StatusBar,
  StyleSheet,
  Text,
  TextInput,
  TouchableOpacity,
  View,
} from "react-native";
import MapView, { Circle, Marker } from "react-native-maps";
import { db } from "../../firebaseConfig";
type SOSAlert = {
  id: string;
  name: string;
  emergency: string;
  lat: number;
  lng: number;
  caseId: string;
  time: string;
  date: string;
};

export default function App() {
  const [phone, setPhone] = useState("");
  const [started, setStarted] = useState(false);
  const [location, setLocation] = useState<Location.LocationObject | null>(null);
  const [loadingGPS, setLoadingGPS] = useState(false);
  const [lastUpdated, setLastUpdated] = useState<string | null>(null);

  const [activeAlert, setActiveAlert] = useState<SOSAlert | null>(null);
  const [seenAlerts, setSeenAlerts] = useState<Set<string>>(new Set());
  const sheetAnim = useRef(new Animated.Value(420)).current;
  const pulseAnim = useRef(new Animated.Value(1)).current;

  useEffect(() => {
    if (started) {
      startTracking();
      listenForAlerts();
    }
  }, [started]);

  useEffect(() => {
    if (activeAlert) {
      Animated.spring(sheetAnim, {
        toValue: 0,
        useNativeDriver: true,
        tension: 55,
        friction: 11,
      }).start();
      Animated.loop(
        Animated.sequence([
          Animated.timing(pulseAnim, { toValue: 1.06, duration: 600, useNativeDriver: true }),
          Animated.timing(pulseAnim, { toValue: 1, duration: 600, useNativeDriver: true }),
        ])
      ).start();
    } else {
      pulseAnim.stopAnimation();
      Animated.timing(sheetAnim, {
        toValue: 420,
        duration: 220,
        useNativeDriver: true,
      }).start();
    }
  }, [activeAlert]);

  const listenForAlerts = () => {
    const alertsRef = ref(db, "sos_alerts");
    onValue(alertsRef, (snapshot) => {
      if (!snapshot.exists()) return;
      const data = snapshot.val();
      const entries = Object.entries(data) as [string, any][];
      const latest = entries
        .map(([id, val]) => ({ id, ...val }))
        .sort((a, b) => b.timestamp - a.timestamp)
        .find((a) => !seenAlerts.has(a.id));
      if (latest) {
        setActiveAlert({
          id: latest.id,
          name: latest.name,
          emergency: latest.emergency,
          lat: latest.lat,
          lng: latest.lng,
          caseId: latest.caseId,
          time: latest.time,
          date: latest.date,
        });
      }
    });
  };

  const dismissAlert = () => {
    if (activeAlert) {
      setSeenAlerts((prev) => new Set(prev).add(activeAlert.id));
      setActiveAlert(null);
    }
  };

  const openInMaps = () => {
    if (!activeAlert) return;
    Linking.openURL(`https://www.google.com/maps/search/?api=1&query=${activeAlert.lat},${activeAlert.lng}`);
  };

  const startTracking = async () => {
    setLoadingGPS(true);
    const { status } = await Location.requestForegroundPermissionsAsync();
    if (status !== "granted") {
      alert("Location permission denied");
      setLoadingGPS(false);
      return;
    }
    Location.watchPositionAsync(
      { accuracy: Location.Accuracy.High, timeInterval: 5000 },
      async (loc) => {
        setLocation(loc);
        setLoadingGPS(false);
        setLastUpdated(new Date().toLocaleTimeString());
        await set(ref(db, "workers_location/worker_" + phone.replace("+", "")), {
          lat: loc.coords.latitude,
          lng: loc.coords.longitude,
          phone: phone,
        });
      }
    );
  };

  // ── REGISTER SCREEN ──────────────────────────────────────────────
  if (!started) {
    return (
      <View style={styles.container}>
        <StatusBar barStyle="dark-content" backgroundColor="#f5f5f5" />
        <View style={styles.registerInner}>
          <View style={styles.logoBlock}>
            <View style={styles.logoBar} />
            <Text style={styles.logoTitle}>RAKSHAK</Text>
            <View style={styles.logoBar} />
          </View>
          <Text style={styles.logoSub}>DISASTER RESPONSE NETWORK</Text>
          <Text style={styles.logoRole}>WORKER TERMINAL</Text>

          <View style={styles.registerCard}>
            <Text style={styles.registerCardLabel}>OPERATOR PHONE</Text>
            <View style={styles.inputWrapper}>
              <Text style={styles.inputPrefix}>+</Text>
              <TextInput
                placeholder="91 XXXXX XXXXX"
                placeholderTextColor="#a3a3a3"
                value={phone}
                onChangeText={setPhone}
                style={styles.input}
                keyboardType="phone-pad"
              />
            </View>
            <Text style={styles.inputHint}>
              SOS alerts will be routed to this number via SMS and in-app notification.
            </Text>

            <TouchableOpacity
              style={[styles.startBtn, !phone && styles.startBtnDisabled]}
              onPress={() => {
                if (!phone) { alert("Enter a phone number"); return; }
                setStarted(true);
              }}
              disabled={!phone}
              activeOpacity={0.8}
            >
              <View style={styles.startBtnInner}>
                <Text style={styles.startBtnText}>ACTIVATE SHIFT</Text>
                <View style={styles.startBtnArrow}>
                  <Text style={styles.startBtnArrowText}>›</Text>
                </View>
              </View>
            </TouchableOpacity>
          </View>

          <Text style={styles.registerFooter}>
            Your GPS coordinates will broadcast to the network while on shift.
          </Text>
        </View>
      </View>
    );
  }

  // ── TRACKING SCREEN ──────────────────────────────────────────────
  return (
    <View style={styles.lightContainer}>
      <StatusBar barStyle="dark-content" backgroundColor="#ffffff" />

      {/* Header */}
      <View style={styles.trackingHeader}>
        <View style={styles.trackingHeaderLeft}>
          <Text style={styles.trackingBrand}>RAKSHAK</Text>
          <Text style={styles.trackingPhone}>{phone}</Text>
        </View>
        <View style={[styles.statusPill, loadingGPS && styles.statusPillWaiting]}>
          <View style={[styles.statusDot, loadingGPS && styles.statusDotWaiting]} />
          <Text style={[styles.statusText, loadingGPS && styles.statusTextWaiting]}>
            {loadingGPS ? "ACQUIRING" : "ON DUTY"}
          </Text>
        </View>
      </View>

      {/* Map */}
      <View style={styles.mapWrapper}>
        {loadingGPS ? (
          <View style={styles.mapPlaceholder}>
            <ActivityIndicator color="#dc2626" size="large" />
            <Text style={styles.mapPlaceholderText}>ACQUIRING GPS SIGNAL</Text>
          </View>
        ) : location ? (
          <MapView
            style={styles.map}
            mapType="standard"
            initialRegion={{
              latitude: location.coords.latitude,
              longitude: location.coords.longitude,
              latitudeDelta: 0.012,
              longitudeDelta: 0.012,
            }}
            showsUserLocation={false}
            followsUserLocation={true}
          >
            <Marker
              coordinate={{ latitude: location.coords.latitude, longitude: location.coords.longitude }}
              title="Your Position"
              description={phone}
              pinColor="#dc2626"
            />
            <Circle
              center={{ latitude: location.coords.latitude, longitude: location.coords.longitude }}
              radius={500}
              fillColor="rgba(220,38,38,0.07)"
              strokeColor="rgba(220,38,38,0.4)"
              strokeWidth={1.5}
            />
            {activeAlert && (
              <Marker
                coordinate={{ latitude: activeAlert.lat, longitude: activeAlert.lng }}
                title={activeAlert.name}
                description={activeAlert.emergency}
                pinColor="#f97316"
              />
            )}
          </MapView>
        ) : (
          <View style={styles.mapPlaceholder}>
            <Text style={styles.mapErrorText}>NO GPS SIGNAL</Text>
          </View>
        )}

        {/* Overlay grid lines for tactical feel */}
        <View style={styles.mapCornerTL} />
        <View style={styles.mapCornerTR} />
        <View style={styles.mapCornerBL} />
        <View style={styles.mapCornerBR} />
      </View>

      {/* Data strip */}
      <View style={styles.dataStrip}>
        <View style={styles.dataCell}>
          <Text style={styles.dataCellLabel}>LAT</Text>
          <Text style={styles.dataCellValue}>
            {location ? location.coords.latitude.toFixed(5) : "--"}
          </Text>
        </View>
        <View style={styles.dataDivider} />
        <View style={styles.dataCell}>
          <Text style={styles.dataCellLabel}>LNG</Text>
          <Text style={styles.dataCellValue}>
            {location ? location.coords.longitude.toFixed(5) : "--"}
          </Text>
        </View>
        <View style={styles.dataDivider} />
        <View style={styles.dataCell}>
          <Text style={styles.dataCellLabel}>SYNC</Text>
          <Text style={[styles.dataCellValue, styles.dataCellRed]}>
            {lastUpdated ?? "--"}
          </Text>
        </View>
      </View>

      {/* ── ALERT BOTTOM SHEET ── */}
      {activeAlert && (
        <>
          <TouchableOpacity style={styles.scrim} activeOpacity={1} onPress={dismissAlert} />
          <Animated.View style={[styles.sheet, { transform: [{ translateY: sheetAnim }] }]}>
            <View style={styles.sheetAccentLine} />

            <View style={styles.sheetHeader}>
              <Animated.View style={[styles.sheetBadge, { transform: [{ scale: pulseAnim }] }]}>
                <Text style={styles.sheetBadgeText}>INCOMING ALERT</Text>
              </Animated.View>
              <Text style={styles.sheetCaseId}>{activeAlert.caseId}</Text>
            </View>

            <View style={styles.sheetDataBlock}>
              <View style={styles.sheetDataRow}>
                <Text style={styles.sheetDataLabel}>SENDER</Text>
                <Text style={styles.sheetDataValue}>{activeAlert.name}</Text>
              </View>
              <View style={styles.sheetDataRow}>
                <Text style={styles.sheetDataLabel}>EMERGENCY</Text>
                <Text style={[styles.sheetDataValue, styles.sheetDataRed]} numberOfLines={2}>
                  {activeAlert.emergency}
                </Text>
              </View>
              <View style={styles.sheetDataRow}>
                <Text style={styles.sheetDataLabel}>TIME</Text>
                <Text style={styles.sheetDataValue}>{activeAlert.time}  {activeAlert.date}</Text>
              </View>
              <View style={[styles.sheetDataRow, { borderBottomWidth: 0 }]}>
                <Text style={styles.sheetDataLabel}>COORDS</Text>
                <Text style={[styles.sheetDataValue, styles.sheetDataMono]}>
                  {activeAlert.lat.toFixed(4)}, {activeAlert.lng.toFixed(4)}
                </Text>
              </View>
            </View>

            <View style={styles.sheetActions}>
              <TouchableOpacity style={styles.mapsBtn} onPress={openInMaps} activeOpacity={0.85}>
                <Text style={styles.mapsBtnText}>NAVIGATE TO LOCATION</Text>
              </TouchableOpacity>
              <TouchableOpacity style={styles.dismissBtn} onPress={dismissAlert} activeOpacity={0.85}>
                <Text style={styles.dismissBtnText}>DISMISS</Text>
              </TouchableOpacity>
            </View>
          </Animated.View>
        </>
      )}
    </View>
  );
}

const MONO = Platform.OS === "ios" ? "Courier" : "monospace";

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: "#f5f5f5" },
  lightContainer: { flex: 1, backgroundColor: "#ffffff" },

  registerInner: {
    flex: 1, alignItems: "center", justifyContent: "center",
    paddingHorizontal: 28, paddingTop: Platform.OS === "ios" ? 60 : 40,
  },
  logoBlock: { flexDirection: "row", alignItems: "center", gap: 12, marginBottom: 8 },
  logoBar: { width: 28, height: 3, backgroundColor: "#dc2626" },
  logoTitle: {
    fontSize: 36, fontWeight: "900", color: "#1a1a1a",
    letterSpacing: 6, fontFamily: MONO,
  },
  logoSub: {
    fontSize: 9, color: "#dc2626", letterSpacing: 4,
    fontWeight: "700", marginBottom: 4,
  },
  logoRole: {
    fontSize: 9, color: "#a3a3a3", letterSpacing: 3,
    fontWeight: "600", marginBottom: 40,
  },

  registerCard: {
    width: "100%", backgroundColor: "#ffffff",
    borderRadius: 4, padding: 22, marginBottom: 20,
    borderWidth: 1, borderColor: "#e5e5e5",
    borderLeftWidth: 3, borderLeftColor: "#dc2626",
    elevation: 2, shadowColor: "#000", shadowOpacity: 0.05, shadowRadius: 10,
  },
  registerCardLabel: {
    fontSize: 9, color: "#dc2626", letterSpacing: 3,
    fontWeight: "800", marginBottom: 12,
  },
  inputWrapper: {
    flexDirection: "row", alignItems: "center",
    backgroundColor: "#f9f9f9", borderWidth: 1, borderColor: "#e5e5e5",
    borderRadius: 4, marginBottom: 10,
  },
  inputPrefix: {
    color: "#dc2626", fontSize: 16, fontWeight: "700",
    paddingLeft: 14, paddingRight: 4, fontFamily: MONO,
  },
  input: {
    flex: 1, paddingHorizontal: 8, paddingVertical: 13,
    color: "#1a1a1a", fontSize: 15, fontFamily: MONO,
  },
  inputHint: {
    fontSize: 10, color: "#a3a3a3", lineHeight: 15,
    marginBottom: 4, letterSpacing: 0.3,
  },
  startBtn: {
    marginTop: 18, backgroundColor: "#dc2626",
    borderRadius: 4, overflow: "hidden",
  },
  startBtnDisabled: { backgroundColor: "#e5e5e5" },
  startBtnInner: {
    flexDirection: "row", alignItems: "center",
    justifyContent: "space-between", paddingVertical: 14, paddingHorizontal: 18,
  },
  startBtnText: {
    color: "#ffffff", fontWeight: "800",
    fontSize: 13, letterSpacing: 3, fontFamily: MONO,
  },
  startBtnArrow: {
    width: 26, height: 26, borderRadius: 13,
    backgroundColor: "rgba(255,255,255,0.2)",
    alignItems: "center", justifyContent: "center",
  },
  startBtnArrowText: { color: "#fff", fontSize: 18, lineHeight: 22 },

  registerFooter: {
    fontSize: 10, color: "#a3a3a3", textAlign: "center",
    lineHeight: 15, letterSpacing: 0.3,
  },

  trackingHeader: {
    backgroundColor: "#ffffff",
    paddingTop: Platform.OS === "ios" ? 56 : 36,
    paddingBottom: 14, paddingHorizontal: 20,
    flexDirection: "row", justifyContent: "space-between", alignItems: "flex-end",
    borderBottomWidth: 1, borderBottomColor: "#e5e5e5",
  },
  trackingHeaderLeft: {},
  trackingBrand: {
    fontSize: 11, color: "#dc2626", letterSpacing: 4,
    fontWeight: "900", fontFamily: MONO, marginBottom: 2,
  },
  trackingPhone: { color: "#1a1a1a", fontSize: 17, fontWeight: "800", fontFamily: MONO },
  statusPill: {
    flexDirection: "row", alignItems: "center",
    backgroundColor: "#f5f5f5", borderRadius: 3,
    paddingHorizontal: 10, paddingVertical: 5, gap: 7,
    borderWidth: 1, borderColor: "#e5e5e5",
  },
  statusPillWaiting: { borderColor: "#fbbf24" },
  statusDot: { width: 6, height: 6, borderRadius: 3, backgroundColor: "#dc2626" },
  statusDotWaiting: { backgroundColor: "#fbbf24" },
  statusText: { color: "#dc2626", fontSize: 10, fontWeight: "800", letterSpacing: 2, fontFamily: MONO },
  statusTextWaiting: { color: "#fbbf24" },

  mapWrapper: { flex: 1, position: "relative", backgroundColor: "#f0f0f0" },
  map: { flex: 1 },
  mapPlaceholder: {
    flex: 1, alignItems: "center", justifyContent: "center",
    gap: 14, backgroundColor: "#f5f5f5",
  },
  mapPlaceholderText: { color: "#a3a3a3", fontSize: 11, letterSpacing: 3, fontFamily: MONO },
  mapErrorText: { color: "#dc2626", fontSize: 11, letterSpacing: 3, fontFamily: MONO },

  mapCornerTL: {
    position: "absolute", top: 12, left: 12,
    width: 18, height: 18,
    borderTopWidth: 2, borderLeftWidth: 2, borderColor: "#dc2626",
  },
  mapCornerTR: {
    position: "absolute", top: 12, right: 12,
    width: 18, height: 18,
    borderTopWidth: 2, borderRightWidth: 2, borderColor: "#dc2626",
  },
  mapCornerBL: {
    position: "absolute", bottom: 12, left: 12,
    width: 18, height: 18,
    borderBottomWidth: 2, borderLeftWidth: 2, borderColor: "#dc2626",
  },
  mapCornerBR: {
    position: "absolute", bottom: 12, right: 12,
    width: 18, height: 18,
    borderBottomWidth: 2, borderRightWidth: 2, borderColor: "#dc2626",
  },

  dataStrip: {
    backgroundColor: "#ffffff", flexDirection: "row",
    borderTopWidth: 1, borderTopColor: "#e5e5e5",
    paddingVertical: 12,
  },
  dataCell: { flex: 1, alignItems: "center" },
  dataDivider: { width: 1, backgroundColor: "#f1f1f1", marginVertical: 4 },
  dataCellLabel: {
    fontSize: 8, color: "#a3a3a3", letterSpacing: 2,
    fontWeight: "700", marginBottom: 4, fontFamily: MONO,
  },
  dataCellValue: { color: "#444", fontSize: 11, fontFamily: MONO, fontWeight: "600" },
  dataCellRed: { color: "#dc2626" },

  scrim: { ...StyleSheet.absoluteFillObject, backgroundColor: "rgba(0,0,0,0.4)" },
  sheet: {
    position: "absolute", bottom: 0, left: 0, right: 0,
    backgroundColor: "#ffffff",
    borderTopLeftRadius: 12, borderTopRightRadius: 12,
    paddingHorizontal: 22,
    paddingBottom: Platform.OS === "ios" ? 44 : 28,
    paddingTop: 0,
    elevation: 20, shadowColor: "#000", shadowOpacity: 0.2, shadowRadius: 15,
  },
  sheetAccentLine: {
    height: 4, backgroundColor: "#dc2626",
    width: "100%", alignSelf: "center",
    borderTopLeftRadius: 12, borderTopRightRadius: 12,
    marginBottom: 20,
  },
  sheetHeader: {
    flexDirection: "row", justifyContent: "space-between",
    alignItems: "center", marginBottom: 18,
  },
  sheetBadge: {
    backgroundColor: "#dc2626", borderRadius: 3,
    paddingHorizontal: 10, paddingVertical: 6,
  },
  sheetBadgeText: { color: "#fff", fontSize: 10, fontWeight: "900", letterSpacing: 2.5, fontFamily: MONO },
  sheetCaseId: { fontSize: 10, color: "#a3a3a3", fontFamily: MONO, letterSpacing: 1 },

  sheetDataBlock: {
    backgroundColor: "#f9f9f9", borderRadius: 4,
    borderWidth: 1, borderColor: "#e5e5e5",
    marginBottom: 20, overflow: "hidden",
  },
  sheetDataRow: {
    flexDirection: "row", justifyContent: "space-between", alignItems: "flex-start",
    paddingVertical: 12, paddingHorizontal: 16,
    borderBottomWidth: 1, borderBottomColor: "#eeeeee",
  },
  sheetDataLabel: {
    fontSize: 9, color: "#a3a3a3", letterSpacing: 2,
    fontWeight: "700", marginTop: 2, width: 78, fontFamily: MONO,
  },
  sheetDataValue: {
    fontSize: 13, color: "#1a1a1a", fontWeight: "600",
    flex: 1, textAlign: "right",
  },
  sheetDataRed: { color: "#dc2626", fontWeight: "700" },
  sheetDataMono: { fontFamily: MONO, fontSize: 12, color: "#666" },

  sheetActions: { gap: 10 },
  mapsBtn: {
    backgroundColor: "#dc2626", borderRadius: 4,
    paddingVertical: 15, alignItems: "center",
  },
  mapsBtnText: { color: "#fff", fontWeight: "900", fontSize: 12, letterSpacing: 3, fontFamily: MONO },
  dismissBtn: {
    backgroundColor: "#ffffff", borderRadius: 4,
    paddingVertical: 13, alignItems: "center",
    borderWidth: 1, borderColor: "#e5e5e5",
  },
  dismissBtnText: { color: "#666", fontWeight: "700", fontSize: 11, letterSpacing: 2, fontFamily: MONO },
});