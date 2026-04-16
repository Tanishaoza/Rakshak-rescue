import { MaterialCommunityIcons, MaterialIcons } from "@expo/vector-icons";
import * as Location from "expo-location";
import { off, onValue, ref, set, update } from "firebase/database";
import React, { useEffect, useRef, useState } from "react";
import {
  Alert,
  Animated,
  Modal,
  SafeAreaView,
  StatusBar,
  StyleSheet,
  Text,
  TouchableOpacity,
  View
} from "react-native";
import MapView, { Marker, Polyline, PROVIDER_GOOGLE } from "react-native-maps";
import { db } from "../../firebaseConfig";

// ─── Light Design Tokens ────────────────────────────────────────────────────────
const C = {
  bg: "#F8FAFC", // light slate background
  surface: "#FFFFFF", // pure white cards
  surfaceHigh: "#F1F5F9", // light gray elevation
  border: "#E2E8F0",
  red: "#EF4444", // vibrant red
  redDim: "#FEE2E2", // soft red wash
  blue: "#3B82F6", // clear blue
  blueDim: "#DBEAFE", // soft blue wash
  green: "#10B981",
  greenDim: "#D1FAE5",
  amber: "#F59E0B",
  textPrimary: "#0F172A", // deep navy text
  textSecond: "#475569", // slate gray
  textMuted: "#94A3B8", // light slate
};

type SosData = {
  id: string;
  latitude: number;
  longitude: number;
  status: string;
  [key: string]: any;
};

// ─── Pulsing Ring Component ──────────────────────────────────────────────────
function PulseRing({ color, active }: { color: string; active: boolean }) {
  const scale = useRef(new Animated.Value(1)).current;
  const opacity = useRef(new Animated.Value(0.4)).current;

  useEffect(() => {
    if (!active) return;
    const pulse = Animated.loop(
      Animated.parallel([
        Animated.sequence([
          Animated.timing(scale, {
            toValue: 1.5,
            duration: 1000,
            useNativeDriver: true,
          }),
          Animated.timing(scale, {
            toValue: 1,
            duration: 1000,
            useNativeDriver: true,
          }),
        ]),
        Animated.sequence([
          Animated.timing(opacity, {
            toValue: 0,
            duration: 1000,
            useNativeDriver: true,
          }),
          Animated.timing(opacity, {
            toValue: 0.4,
            duration: 1000,
            useNativeDriver: true,
          }),
        ]),
      ]),
    );
    pulse.start();
    return () => pulse.stop();
  }, [active]);

  if (!active) return null;
  return (
    <Animated.View
      style={{
        position: "absolute",
        width: 160,
        height: 160,
        borderRadius: 80,
        borderWidth: 3,
        borderColor: color,
        transform: [{ scale }],
        opacity,
      }}
    />
  );
}

export default function VolunteerDashboard() {
  const [isAvailable, setIsAvailable] = useState(true);
  const [isResponding, setIsResponding] = useState(false);
  const [sosData, setSosData] = useState<SosData | null>(null);
  const [showPopup, setShowPopup] = useState(false);
  const [userLocation, setUserLocation] = useState<any>(null);

  const mapRef = useRef<MapView | null>(null);
  const locationSub = useRef<Location.LocationSubscription | null>(null);
  const popupOpacity = useRef(new Animated.Value(0)).current;

  useEffect(() => {
    if (showPopup) {
      Animated.timing(popupOpacity, {
        toValue: 1,
        duration: 300,
        useNativeDriver: true,
      }).start();
    } else {
      popupOpacity.setValue(0);
    }
  }, [showPopup]);

  useEffect(() => {
    (async () => {
      const { status } = await Location.requestForegroundPermissionsAsync();
      if (status !== "granted") return;
      const loc = await Location.getCurrentPositionAsync({});
      setUserLocation(loc.coords);
    })();
  }, []);

  useEffect(() => {
    if (!isAvailable || isResponding) return;
    const sosRef = ref(db, "active_emergencies");
    onValue(sosRef, (snapshot) => {
      const data = snapshot.val();
      if (!data) return;
      const latestKey = Object.keys(data).pop();
      const latest = data[latestKey!];
      if (latest?.status === "ACTIVE") {
        setSosData({ id: latestKey!, ...latest });
        setShowPopup(true);
      }
    });
    return () => off(sosRef);
  }, [isAvailable, isResponding]);

  const acceptSOS = async () => {
    if (!sosData?.id) return;
    setShowPopup(false);
    setIsResponding(true);
    try {
      await update(ref(db, `active_emergencies/${sosData.id}`), {
        status: "RESPONDING",
      });
      locationSub.current = await Location.watchPositionAsync(
        { accuracy: Location.Accuracy.High, distanceInterval: 5 },
        (loc) => {
          setUserLocation(loc.coords);
          set(ref(db, `active_emergencies/${sosData.id}/volunteerLocation`), {
            latitude: loc.coords.latitude,
            longitude: loc.coords.longitude,
          });
        },
      );
    } catch (e) {
      console.error(e);
    }
  };

  const completeMission = async () => {
    if (!sosData?.id) return;
    Alert.alert(
      "Complete Mission?",
      "Confirm that you have assisted the victim.",
      [
        { text: "Cancel", style: "cancel" },
        {
          text: "Complete",
          style: "default",
          onPress: async () => {
            await update(ref(db, `active_emergencies/${sosData.id}`), {
              status: "COMPLETED",
            });
            stopMissionLocally("Mission Complete! Great work.");
          },
        },
      ],
    );
  };

  const stopMissionLocally = (msg: string) => {
    locationSub.current?.remove();
    setIsResponding(false);
    setSosData(null);
    Alert.alert("RAKSHAK", msg);
  };

  const shieldColor = isResponding
    ? C.green
    : isAvailable
      ? C.blue
      : C.textMuted;
  const statusLabel = isResponding
    ? "RESCUE IN PROGRESS"
    : isAvailable
      ? "STANDING BY"
      : "OFFLINE";
  const statusColor = isResponding
    ? C.green
    : isAvailable
      ? C.blue
      : C.textMuted;

  return (
    <SafeAreaView style={s.root}>
      <StatusBar barStyle="dark-content" backgroundColor={C.surface} />

      {/* HEADER */}
      <View style={s.header}>
        <View style={s.headerLeft}>
          <MaterialCommunityIcons name="shield-star" size={28} color={C.red} />
          <View style={{ marginLeft: 10 }}>
            <Text style={s.logoMain}>RAKSHAK</Text>
            <Text style={s.logoSub}>VOLUNTEER NETWORK</Text>
          </View>
        </View>
        <TouchableOpacity
          style={[
            s.togglePill,
            { backgroundColor: isAvailable ? C.blueDim : C.surfaceHigh },
          ]}
          onPress={() => !isResponding && setIsAvailable((v) => !v)}
        >
          <View
            style={[
              s.toggleDot,
              { backgroundColor: isAvailable ? C.blue : C.textMuted },
            ]}
          />
          <Text
            style={[
              s.toggleLabel,
              { color: isAvailable ? C.blue : C.textSecond },
            ]}
          >
            {isAvailable ? "ACTIVE" : "OFFLINE"}
          </Text>
        </TouchableOpacity>
      </View>

      {/* MAP */}
      <View style={s.mapWrapper}>
        {userLocation ? (
          <MapView
            ref={mapRef}
            style={StyleSheet.absoluteFill}
            provider={PROVIDER_GOOGLE}
            customMapStyle={lightMapStyle}
            initialRegion={{
              ...userLocation,
              latitudeDelta: 0.012,
              longitudeDelta: 0.012,
            }}
            showsUserLocation
            showsMyLocationButton={false}
          >
            {sosData && (
              <>
                <Marker
                  coordinate={{
                    latitude: sosData.latitude,
                    longitude: sosData.longitude,
                  }}
                >
                  <View style={s.victimMarker}>
                    <MaterialIcons
                      name="person-pin-circle"
                      size={40}
                      color={C.red}
                    />
                  </View>
                </Marker>
                <Polyline
                  coordinates={[
                    userLocation,
                    {
                      latitude: sosData.latitude,
                      longitude: sosData.longitude,
                    },
                  ]}
                  strokeWidth={4}
                  strokeColor={C.blue}
                  lineDashPattern={[1, 5]}
                />
              </>
            )}
          </MapView>
        ) : (
          <View style={s.mapLoading}>
            <Text style={s.mapLoadingText}>Loading Map Interface...</Text>
          </View>
        )}
      </View>

      {/* ACTION AREA */}
      <View style={s.actionArea}>
        <View
          style={[
            s.statusBadge,
            {
              backgroundColor: statusColor + "15",
              borderColor: statusColor + "30",
            },
          ]}
        >
          <View style={[s.dot, { backgroundColor: statusColor }]} />
          <Text style={[s.statusText, { color: statusColor }]}>
            {statusLabel}
          </Text>
        </View>

        <View style={s.shieldWrap}>
          <PulseRing color={shieldColor} active={isResponding} />
          <TouchableOpacity
            style={[
              s.shieldBtn,
              {
                backgroundColor: C.surface,
                borderColor: shieldColor,
                elevation: 5,
                shadowOpacity: 0.1,
              },
            ]}
            onLongPress={isResponding ? completeMission : undefined}
            activeOpacity={0.9}
          >
            <MaterialCommunityIcons
              name={
                isResponding
                  ? "check-decagram"
                  : isAvailable
                    ? "shield-account"
                    : "shield-off"
              }
              size={68}
              color={shieldColor}
            />
          </TouchableOpacity>
        </View>

        <Text style={s.hintText}>
          {isResponding
            ? "Long press the shield once help is provided"
            : isAvailable
              ? "Waiting for nearby emergencies..."
              : "Toggle active to start receiving alerts"}
        </Text>
      </View>

      {/* POPUP MODAL */}
      <Modal visible={showPopup} transparent animationType="none">
        <Animated.View style={[s.overlay, { opacity: popupOpacity }]}>
          <View style={s.popup}>
            <View style={s.popupHeader}>
              <View style={s.alertIconCircle}>
                <MaterialIcons name="crisis-alert" size={40} color={C.red} />
              </View>
              <Text style={s.popupTitle}>Emergency Alert</Text>
              <Text style={s.popupSub}>
                A person nearby has triggered an SOS signal.
              </Text>
            </View>

            <TouchableOpacity style={s.acceptBtn} onPress={acceptSOS}>
              <Text style={s.acceptText}>ACCEPT MISSION</Text>
            </TouchableOpacity>

            <TouchableOpacity
              style={s.ignoreBtn}
              onPress={() => setShowPopup(false)}
            >
              <Text style={s.ignoreText}>Ignore</Text>
            </TouchableOpacity>
          </View>
        </Animated.View>
      </Modal>
    </SafeAreaView>
  );
}

const s = StyleSheet.create({
  root: { flex: 1, backgroundColor: C.bg },
  header: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between",
    paddingHorizontal: 20,
    paddingVertical: 16,
    backgroundColor: C.surface,
    borderBottomWidth: 1,
    borderBottomColor: C.border,
  },
  headerLeft: { flexDirection: "row", alignItems: "center" },
  logoMain: {
    fontSize: 20,
    fontWeight: "900",
    color: C.textPrimary,
    letterSpacing: 1,
  },
  logoSub: {
    fontSize: 10,
    fontWeight: "600",
    color: C.textMuted,
    letterSpacing: 0.5,
  },
  togglePill: {
    flexDirection: "row",
    alignItems: "center",
    paddingHorizontal: 12,
    paddingVertical: 8,
    borderRadius: 20,
    gap: 8,
  },
  toggleDot: { width: 8, height: 8, borderRadius: 4 },
  toggleLabel: { fontSize: 12, fontWeight: "700" },

  mapWrapper: {
    height: 300,
    backgroundColor: C.surfaceHigh,
    margin: 16,
    borderRadius: 24,
    overflow: "hidden",
    borderWidth: 1,
    borderColor: C.border,
  },
  mapLoading: { flex: 1, alignItems: "center", justifyContent: "center" },
  mapLoadingText: { color: C.textMuted, fontWeight: "600" },
  victimMarker: {
    padding: 4,
    backgroundColor: "white",
    borderRadius: 20,
    elevation: 4,
    shadowOpacity: 0.2,
  },

  actionArea: {
    flex: 1,
    alignItems: "center",
    justifyContent: "center",
    paddingBottom: 40,
  },
  statusBadge: {
    flexDirection: "row",
    alignItems: "center",
    borderWidth: 1,
    borderRadius: 20,
    paddingHorizontal: 16,
    paddingVertical: 8,
    gap: 8,
    marginBottom: 30,
  },
  statusText: { fontSize: 12, fontWeight: "800", letterSpacing: 1 },
  shieldWrap: {
    alignItems: "center",
    justifyContent: "center",
    width: 160,
    height: 160,
    marginBottom: 25,
  },
  shieldBtn: {
    width: 130,
    height: 130,
    borderRadius: 65,
    borderWidth: 2,
    alignItems: "center",
    justifyContent: "center",
    backgroundColor: "white",
    shadowColor: "#000",
    shadowOffset: { width: 0, height: 4 },
    shadowRadius: 10,
  },
  hintText: {
    color: C.textSecond,
    fontSize: 14,
    fontWeight: "500",
    textAlign: "center",
    paddingHorizontal: 40,
  },
  dot: { width: 8, height: 8, borderRadius: 4 },

  overlay: {
    flex: 1,
    backgroundColor: "rgba(15, 23, 42, 0.4)", // blur-like overlay
    justifyContent: "center",
    alignItems: "center",
    padding: 24,
  },
  popup: {
    backgroundColor: C.surface,
    borderRadius: 32,
    padding: 30,
    width: "100%",
    alignItems: "center",
    elevation: 20,
    shadowColor: "#000",
    shadowOpacity: 0.2,
    shadowRadius: 15,
  },
  alertIconCircle: {
    width: 80,
    height: 80,
    borderRadius: 40,
    backgroundColor: C.redDim,
    alignItems: "center",
    justifyContent: "center",
    marginBottom: 20,
  },
  popupHeader: { alignItems: "center", marginBottom: 25 },
  popupTitle: { fontSize: 24, fontWeight: "900", color: C.textPrimary },
  popupSub: {
    color: C.textSecond,
    fontSize: 14,
    marginTop: 8,
    textAlign: "center",
    lineHeight: 20,
  },
  acceptBtn: {
    backgroundColor: C.textPrimary,
    borderRadius: 18,
    paddingVertical: 18,
    width: "100%",
    alignItems: "center",
  },
  acceptText: {
    color: "#fff",
    fontSize: 16,
    fontWeight: "800",
    letterSpacing: 1,
  },
  ignoreBtn: { marginTop: 20 },
  ignoreText: { color: C.textMuted, fontSize: 14, fontWeight: "600" },
});

const lightMapStyle = [
  {
    featureType: "administrative",
    elementType: "labels.text.fill",
    stylers: [{ color: "#444444" }],
  },
  {
    featureType: "landscape",
    elementType: "all",
    stylers: [{ color: "#f2f2f2" }],
  },
  { featureType: "poi", elementType: "all", stylers: [{ visibility: "off" }] },
  {
    featureType: "road",
    elementType: "all",
    stylers: [{ saturation: -100 }, { lightness: 45 }],
  },
  {
    featureType: "road.highway",
    elementType: "all",
    stylers: [{ visibility: "simplified" }],
  },
  {
    featureType: "road.arterial",
    elementType: "labels.icon",
    stylers: [{ visibility: "off" }],
  },
  {
    featureType: "transit",
    elementType: "all",
    stylers: [{ visibility: "off" }],
  },
  {
    featureType: "water",
    elementType: "all",
    stylers: [{ color: "#cde2f1" }, { visibility: "on" }],
  },
];
