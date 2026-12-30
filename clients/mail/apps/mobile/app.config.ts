import type { ExpoConfig } from "expo/config";

// Set EAS_PROJECT_ID to your own Expo project to enable EAS builds and updates.
const easProjectId = process.env.EAS_PROJECT_ID?.trim() || undefined;

const config: ExpoConfig = {
  name: "Bastionary Mail",
  slug: "bastionary-mail",
  scheme: "bastionary-mail",
  version: "1.0.0",
  orientation: "portrait",
  icon: "./assets/icon.png",
  userInterfaceStyle: "dark",
  ios: {
    bundleIdentifier: "com.bastionary.mail",
    supportsTablet: true,
  },
  android: {
    package: "com.bastionary.mail",
    adaptiveIcon: {
      foregroundImage: "./assets/adaptive-icon.png",
      backgroundColor: "#07111f",
    },
    predictiveBackGestureEnabled: false,
  },
  web: {
    bundler: "metro",
    favicon: "./assets/favicon.png",
  },
  experiments: {
    typedRoutes: true,
  },
  plugins: [
    "expo-router",
    "expo-secure-store",
    [
      "expo-splash-screen",
      { image: "./assets/splash-icon.png", resizeMode: "contain", backgroundColor: "#07111f", imageWidth: 200 },
    ],
  ],
  // runtimeVersion gates OTA-update compatibility; "sdkVersion" policy ties it to the
  // installed Expo SDK so a native rebuild is required only on SDK bumps.
  runtimeVersion: { policy: "sdkVersion" },
  ...(easProjectId
    ? { updates: { url: `https://u.expo.dev/${easProjectId}` }, extra: { eas: { projectId: easProjectId } } }
    : {}),
};

export default config;
