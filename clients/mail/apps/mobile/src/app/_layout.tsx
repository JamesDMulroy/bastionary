import "react-native-reanimated";
import "react-native-gesture-handler";

import { useEffect } from "react";
import { ActivityIndicator, View } from "react-native";
import { DarkTheme, Stack, ThemeProvider, useRouter, useSegments } from "expo-router";
import { useFonts } from "expo-font";
import { SpaceGrotesk_500Medium, SpaceGrotesk_700Bold } from "@expo-google-fonts/space-grotesk";
import * as SplashScreen from "expo-splash-screen";
import { StatusBar } from "expo-status-bar";
import { GestureHandlerRootView } from "react-native-gesture-handler";
import { SafeAreaProvider } from "react-native-safe-area-context";
import { AuthProvider, useAuth } from "@/lib/auth-context";

void SplashScreen.preventAutoHideAsync();

const theme = {
  ...DarkTheme,
  colors: {
    ...DarkTheme.colors,
    background: "#07111f",
    card: "#09111d",
    primary: "#79b9ff",
    text: "#f8fafc",
    border: "rgba(120, 144, 168, 0.18)",
    notification: "#fb7185",
  },
};

function AppNavigator() {
  const router = useRouter();
  const segments = useSegments();
  const { status } = useAuth();

  useEffect(() => {
    if (status === "loading") {
      return;
    }

    const inAuthGroup = segments[0] === "(auth)";

    if (status === "anonymous" && !inAuthGroup) {
      router.replace("/login");
    } else if (status === "authenticated" && inAuthGroup) {
      router.replace("/");
    }
  }, [router, segments, status]);

  if (status === "loading") {
    return (
      <View style={{ alignItems: "center", backgroundColor: "#07111f", flex: 1, justifyContent: "center" }}>
        <ActivityIndicator color="#79b9ff" size="large" />
      </View>
    );
  }

  return (
    <Stack screenOptions={{ headerShown: false, animation: "fade" }}>
      <Stack.Screen name="(auth)" />
      <Stack.Screen name="(mail)" />
    </Stack>
  );
}

export default function RootLayout() {
  const [loaded] = useFonts({
    SpaceGrotesk: SpaceGrotesk_500Medium,
    SpaceGroteskBold: SpaceGrotesk_700Bold,
  });

  useEffect(() => {
    if (loaded) {
      void SplashScreen.hideAsync();
    }
  }, [loaded]);

  if (!loaded) {
    return null;
  }

  return (
    <GestureHandlerRootView style={{ flex: 1 }}>
      <SafeAreaProvider>
        <ThemeProvider value={theme}>
          <AuthProvider>
            <StatusBar style="light" />
            <AppNavigator />
          </AuthProvider>
        </ThemeProvider>
      </SafeAreaProvider>
    </GestureHandlerRootView>
  );
}
