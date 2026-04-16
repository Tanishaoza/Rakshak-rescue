import * as Location from 'expo-location';
import * as SMS from 'expo-sms';
import { get, ref, set } from "firebase/database";
import { useEffect, useState } from 'react';
import {
  ActivityIndicator,
  Alert,
  KeyboardAvoidingView,
  Platform,
  ScrollView,
  StatusBar,
  StyleSheet,
  Text,
  TextInput,
  TouchableOpacity,
  View,
} from 'react-native';
import MapView, { Circle, Marker } from 'react-native-maps';
import { db } from "./firebaseConfig";

const MONO = Platform.OS === 'ios' ? 'Courier' : 'monospace';

export default function App() {
  const [name, setName] = useState('');
  const [emergency, setEmergency] = useState('');
  const [sending, setSending] = useState(false);
  const [sent, setSent] = useState(false);
  const [gpsLocation, setGpsLocation] = useState<Location.LocationObject | null>(null);
  const [loadingGPS, setLoadingGPS] = useState(true);

  useEffect(() => { getGPS(); }, []);

  const getGPS = async () => {
    setLoadingGPS(true);
    try {
      const { status } = await Location.requestForegroundPermissionsAsync();
      if (status !== 'granted') { Alert.alert('Location permission required'); setLoadingGPS(false); return; }
      const loc = await Location.getCurrentPositionAsync({ accuracy: Location.Accuracy.High });
      setGpsLocation(loc);
    } catch (e) {}
    setLoadingGPS(false);
  };

  const getDistance = (lat1: number, lon1: number, lat2: number, lon2: number) => {
    const R = 6371;
    const dLat = (lat2 - lat1) * Math.PI / 180;
    const dLon = (lon2 - lon1) * Math.PI / 180;
    const a = Math.sin(dLat / 2) ** 2 + Math.cos(lat1 * Math.PI / 180) * Math.cos(lat2 * Math.PI / 180) * Math.sin(dLon / 2) ** 2;
    return R * 2 * Math.atan2(Math.sqrt(a), Math.sqrt(1 - a));
  };

  const findNearestWorker = (lat: number, lng: number, workers: any[]) => {
    let nearest = null, minDist = Infinity;
    workers.forEach((w: any) => {
      const dist = getDistance(lat, lng, w.lat, w.lng);
      if (dist < minDist) { minDist = dist; nearest = { ...w, distance: dist }; }
    });
    return nearest;
  };

  const sendSOS = async () => {
    if (!name.trim()) { Alert.alert('Required', 'Please enter your name'); return; }
    if (!emergency.trim()) { Alert.alert('Required', 'Please describe your emergency'); return; }
    setSending(true);
    try {
      const smsAvailable = await SMS.isAvailableAsync();
      if (!smsAvailable) { Alert.alert('SMS not available on this device'); setSending(false); return; }
      const lat = gpsLocation?.coords.latitude;
      const lng = gpsLocation?.coords.longitude;
      if (!lat || !lng) { Alert.alert('Location not ready', 'Please wait for GPS to lock'); setSending(false); return; }
      const time = new Date().toLocaleTimeString();
      const date = new Date().toLocaleDateString();
      const caseId = 'SOS-' + Date.now().toString().slice(-5);
      const snapshot = await get(ref(db, "workers_location"));
      if (!snapshot.exists()) { Alert.alert("No workers available"); setSending(false); return; }
      const workers = Object.values(snapshot.val());
      const nearest = findNearestWorker(lat, lng, workers) as any;
      if (!nearest) { Alert.alert("No nearby worker found"); setSending(false); return; }

      await set(ref(db, `sos_alerts/${caseId}`), {
        name, emergency, lat, lng, caseId, time, date,
        timestamp: Date.now(),
      });

      const message =
        `SOS EMERGENCY ALERT\n` +
        `----------------------\n` +
        `Name: ${name}\n` +
        `Emergency: ${emergency}\n` +
        `----------------------\n` +
        `Case ID: ${caseId}\n` +
        `Date: ${date} | Time: ${time}\n` +
        `GPS: ${lat.toFixed(6)}, ${lng.toFixed(6)}\n` +
        `Maps: http://maps.google.com/?q=${lat},${lng}\n` +
        `----------------------\n` +
        `Please respond immediately.`;
      await SMS.sendSMSAsync([nearest.phone], message);
      setSent(true);
      Alert.alert('SOS Sent', `Nearest responder notified (${nearest.distance.toFixed(1)} km away)`);
    } catch (e: any) { Alert.alert('Error', e.message); }
    setSending(false);
  };

  const reset = () => { setName(''); setEmergency(''); setSent(false); getGPS(); };

  // ── SUCCESS SCREEN ───────────────────────────────────────────────
  if (sent) {
    return (
      <View style={styles.successContainer}>
        <StatusBar barStyle="dark-content" backgroundColor="#ffffff" />
        <View style={styles.successContent}>
          <View style={styles.successBox}>
            <View style={styles.successTopLine} />
            <Text style={styles.successLabel}>ALERT DISPATCHED</Text>
            <Text style={styles.successCodeText}>RESPONSE UNIT NOTIFIED</Text>
            <View style={styles.successBottomLine} />
          </View>
          <Text style={styles.successBody}>
            The nearest responder has been notified via SMS and in-app alert.
          </Text>
          <TouchableOpacity style={styles.resetBtn} onPress={reset} activeOpacity={0.8}>
            <Text style={styles.resetBtnText}>NEW REPORT</Text>
          </TouchableOpacity>
        </View>
      </View>
    );
  }

  // ── MAIN FORM ────────────────────────────────────────────────────
  return (
    <KeyboardAvoidingView style={styles.container} behavior={Platform.OS === 'ios' ? 'padding' : 'height'}>
      <StatusBar barStyle="dark-content" backgroundColor="#ffffff" />

      {/* Header */}
      <View style={styles.header}>
        <View style={styles.headerLeft}>
          <Text style={styles.headerBrand}>RAKSHAK</Text>
          <Text style={styles.headerTitle}>EMERGENCY REPORT</Text>
        </View>
        <View style={styles.headerBadge}>
          <Text style={styles.headerBadgeText}>USER</Text>
        </View>
      </View>

      <ScrollView contentContainerStyle={styles.scrollContent} showsVerticalScrollIndicator={false}>

        {/* Step 1 */}
        <View style={styles.fieldBlock}>
          <View style={styles.fieldHeader}>
            <Text style={styles.fieldStep}>01</Text>
            <Text style={styles.fieldLabel}>FULL NAME</Text>
          </View>
          <TextInput
            style={styles.input}
            placeholder="Enter your full name"
            placeholderTextColor="#a3a3a3"
            value={name}
            onChangeText={setName}
          />
        </View>

        {/* Step 2 */}
        <View style={styles.fieldBlock}>
          <View style={styles.fieldHeader}>
            <Text style={styles.fieldStep}>02</Text>
            <Text style={styles.fieldLabel}>NATURE OF EMERGENCY</Text>
          </View>
          <TextInput
            style={[styles.input, styles.inputMulti]}
            placeholder="Describe what is happening..."
            placeholderTextColor="#a3a3a3"
            value={emergency}
            onChangeText={setEmergency}
            multiline
          />
        </View>

        {/* Step 3 */}
        <View style={styles.fieldBlock}>
          <View style={styles.fieldHeader}>
            <Text style={styles.fieldStep}>03</Text>
            <Text style={styles.fieldLabel}>GPS COORDINATES</Text>
          </View>

          {loadingGPS ? (
            <View style={styles.gpsLoading}>
              <ActivityIndicator color="#dc2626" size="small" />
              <Text style={styles.gpsLoadingText}>ACQUIRING SIGNAL...</Text>
            </View>
          ) : gpsLocation ? (
            <View>
              <View style={styles.coordRow}>
                <View style={styles.coordCell}>
                  <Text style={styles.coordLabel}>LAT</Text>
                  <Text style={styles.coordValue}>{gpsLocation.coords.latitude.toFixed(5)}</Text>
                </View>
                <View style={styles.coordDivider} />
                <View style={styles.coordCell}>
                  <Text style={styles.coordLabel}>LNG</Text>
                  <Text style={styles.coordValue}>{gpsLocation.coords.longitude.toFixed(5)}</Text>
                </View>
                <View style={styles.coordDivider} />
                <View style={styles.coordCell}>
                  <Text style={styles.coordLabel}>ACC</Text>
                  <Text style={styles.coordValue}>{Math.round(gpsLocation.coords.accuracy ?? 0)}m</Text>
                </View>
              </View>
              <View style={styles.mapWrapper}>
                <MapView
                  style={styles.map}
                  mapType="standard"
                  initialRegion={{
                    latitude: gpsLocation.coords.latitude,
                    longitude: gpsLocation.coords.longitude,
                    latitudeDelta: 0.012,
                    longitudeDelta: 0.012,
                  }}
                >
                  <Marker coordinate={{ latitude: gpsLocation.coords.latitude, longitude: gpsLocation.coords.longitude }}
                    pinColor="#dc2626" />
                  <Circle
                    center={{ latitude: gpsLocation.coords.latitude, longitude: gpsLocation.coords.longitude }}
                    radius={gpsLocation.coords.accuracy || 50}
                    fillColor="rgba(220,38,38,0.1)"
                    strokeColor="rgba(220,38,38,0.5)"
                    strokeWidth={1.5}
                  />
                </MapView>
                <View style={styles.cornerTL} />
                <View style={styles.cornerTR} />
                <View style={styles.cornerBL} />
                <View style={styles.cornerBR} />
              </View>
            </View>
          ) : (
            <View style={styles.gpsError}>
              <Text style={styles.gpsErrorText}>GPS SIGNAL UNAVAILABLE</Text>
              <TouchableOpacity onPress={getGPS} style={styles.retryBtn}>
                <Text style={styles.retryBtnText}>RETRY</Text>
              </TouchableOpacity>
            </View>
          )}
        </View>

        {/* SOS Button */}
        <TouchableOpacity
          style={[styles.sosBtn, sending && styles.sosBtnSending]}
          onPress={sendSOS}
          disabled={sending}
          activeOpacity={0.85}
        >
          {sending ? (
            <ActivityIndicator color="#fff" />
          ) : (
            <View style={styles.sosBtnInner}>
              <Text style={styles.sosBtnText}>SEND SOS ALERT</Text>
              <View style={styles.sosBtnIndicator} />
            </View>
          )}
        </TouchableOpacity>

        <Text style={styles.disclaimer}>
          An SMS and in-app alert will be sent to the nearest available responder with your GPS coordinates.
        </Text>

      </ScrollView>
    </KeyboardAvoidingView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: '#f5f5f5' },

  // ── Header ──
  header: {
    backgroundColor: '#ffffff',
    paddingTop: Platform.OS === 'ios' ? 56 : 36,
    paddingBottom: 16, paddingHorizontal: 20,
    flexDirection: 'row', justifyContent: 'space-between', alignItems: 'flex-end',
    borderBottomWidth: 1, borderBottomColor: '#e5e5e5',
  },
  headerLeft: {},
  headerBrand: { fontSize: 9, color: '#dc2626', letterSpacing: 4, fontWeight: '900', fontFamily: MONO, marginBottom: 3 },
  headerTitle: { fontSize: 18, fontWeight: '900', color: '#1a1a1a', letterSpacing: 1.5, fontFamily: MONO },
  headerBadge: {
    backgroundColor: '#f1f1f1', borderRadius: 3,
    paddingHorizontal: 10, paddingVertical: 5,
    borderWidth: 1, borderColor: '#e5e5e5',
  },
  headerBadgeText: { color: '#888', fontSize: 9, fontWeight: '800', letterSpacing: 3, fontFamily: MONO },

  scrollContent: { padding: 18, paddingBottom: 44 },

  // ── Field blocks ──
  fieldBlock: {
    marginBottom: 14,
    backgroundColor: '#ffffff',
    borderRadius: 4,
    borderWidth: 1,
    borderColor: '#e5e5e5',
    borderLeftWidth: 3,
    borderLeftColor: '#dc2626',
    overflow: 'hidden',
  },
  fieldHeader: {
    flexDirection: 'row', alignItems: 'center',
    paddingHorizontal: 16, paddingTop: 14, paddingBottom: 10,
    gap: 10,
    borderBottomWidth: 1, borderBottomColor: '#f1f1f1',
  },
  fieldStep: {
    fontSize: 10, color: '#dc2626', fontWeight: '900',
    fontFamily: MONO, letterSpacing: 1,
  },
  fieldLabel: {
    fontSize: 9, color: '#888', letterSpacing: 2.5,
    fontWeight: '700', fontFamily: MONO,
  },
  input: {
    backgroundColor: 'transparent',
    paddingHorizontal: 16, paddingVertical: 13,
    fontSize: 14, color: '#1a1a1a',
  },
  inputMulti: { height: 90, textAlignVertical: 'top' },

  // ── GPS ──
  gpsLoading: {
    flexDirection: 'row', alignItems: 'center',
    gap: 10, padding: 16,
  },
  gpsLoadingText: { color: '#888', fontSize: 10, letterSpacing: 2, fontFamily: MONO },
  gpsError: { padding: 16, alignItems: 'flex-start', gap: 10 },
  gpsErrorText: { color: '#dc2626', fontSize: 10, letterSpacing: 2, fontFamily: MONO },
  retryBtn: {
    borderWidth: 1, borderColor: '#dc2626',
    borderRadius: 3, paddingHorizontal: 14, paddingVertical: 7,
  },
  retryBtnText: { color: '#dc2626', fontSize: 10, fontWeight: '800', letterSpacing: 2, fontFamily: MONO },

  coordRow: {
    flexDirection: 'row', paddingHorizontal: 16, paddingVertical: 12,
    borderBottomWidth: 1, borderBottomColor: '#f1f1f1',
  },
  coordCell: { flex: 1, alignItems: 'center' },
  coordDivider: { width: 1, backgroundColor: '#f1f1f1', marginVertical: 2 },
  coordLabel: { fontSize: 8, color: '#a3a3a3', letterSpacing: 2, fontFamily: MONO, marginBottom: 4 },
  coordValue: { fontSize: 11, color: '#444', fontFamily: MONO },

  mapWrapper: { position: 'relative' },
  map: { height: 190 },
  cornerTL: { position: 'absolute', top: 8, left: 8, width: 14, height: 14, borderTopWidth: 2, borderLeftWidth: 2, borderColor: '#dc2626' },
  cornerTR: { position: 'absolute', top: 8, right: 8, width: 14, height: 14, borderTopWidth: 2, borderRightWidth: 2, borderColor: '#dc2626' },
  cornerBL: { position: 'absolute', bottom: 8, left: 8, width: 14, height: 14, borderBottomWidth: 2, borderLeftWidth: 2, borderColor: '#dc2626' },
  cornerBR: { position: 'absolute', bottom: 8, right: 8, width: 14, height: 14, borderBottomWidth: 2, borderRightWidth: 2, borderColor: '#dc2626' },

  // ── SOS Button ──
  sosBtn: {
    backgroundColor: '#dc2626',
    borderRadius: 4, marginTop: 8, marginBottom: 14,
    paddingVertical: 18,
    shadowColor: '#dc2626',
    shadowOffset: { width: 0, height: 4 },
    shadowOpacity: 0.2, shadowRadius: 8, elevation: 4,
  },
  sosBtnSending: { backgroundColor: '#ef4444', shadowOpacity: 0 },
  sosBtnInner: {
    flexDirection: 'row', alignItems: 'center',
    justifyContent: 'center', gap: 12,
  },
  sosBtnText: { color: '#fff', fontSize: 14, fontWeight: '900', letterSpacing: 4, fontFamily: MONO },
  sosBtnIndicator: {
    width: 8, height: 8, borderRadius: 4, backgroundColor: 'rgba(255,255,255,0.6)',
  },

  disclaimer: {
    fontSize: 9, color: '#a3a3a3', textAlign: 'center',
    lineHeight: 15, letterSpacing: 0.3,
  },

  // ── Success screen ──
  successContainer: { flex: 1, backgroundColor: '#ffffff' },
  successContent: {
    flex: 1, alignItems: 'center', justifyContent: 'center', padding: 32,
  },
  successBox: {
    alignItems: 'center', marginBottom: 28, width: '100%',
  },
  successTopLine: { width: 60, height: 3, backgroundColor: '#dc2626', marginBottom: 20 },
  successLabel: {
    fontSize: 22, fontWeight: '900', color: '#1a1a1a',
    letterSpacing: 4, fontFamily: MONO, marginBottom: 8,
  },
  successCodeText: {
    fontSize: 10, color: '#dc2626', letterSpacing: 3,
    fontFamily: MONO, marginBottom: 20,
  },
  successBottomLine: { width: 60, height: 3, backgroundColor: '#e5e5e5' },
  successBody: {
    fontSize: 12, color: '#666', textAlign: 'center',
    lineHeight: 19, marginBottom: 36, letterSpacing: 0.3,
  },
  resetBtn: {
    borderWidth: 1, borderColor: '#e5e5e5', borderRadius: 4,
    paddingHorizontal: 32, paddingVertical: 13,
  },
  resetBtnText: { color: '#888', fontWeight: '800', fontSize: 10, letterSpacing: 3, fontFamily: MONO },
});