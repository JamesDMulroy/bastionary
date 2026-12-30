import { useEffect, useMemo, useState } from "react";
import { Pressable, StyleSheet, Text, View } from "react-native";
import { Redirect } from "expo-router";
import * as AuthSession from "expo-auth-session";
import * as WebBrowser from "expo-web-browser";
import { useAuth } from "@/lib/auth-context";

WebBrowser.maybeCompleteAuthSession();

function requireEnv(name: string): string {
  const value = process.env[name];
  if (!value) {
    throw new Error(`Missing ${name}.`);
  }

  return value;
}

export default function LoginScreen() {
  const { session, status, applyTokenResponse } = useAuth();
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const clientId = process.env.EXPO_PUBLIC_BASTIONARY_OIDC_CLIENT_ID ?? "";
  const authorizationEndpoint = process.env.EXPO_PUBLIC_BASTIONARY_OIDC_AUTHORIZE_ENDPOINT ?? "";
  const tokenEndpoint = process.env.EXPO_PUBLIC_BASTIONARY_OIDC_TOKEN_ENDPOINT ?? "";
  const scope = process.env.EXPO_PUBLIC_BASTIONARY_OIDC_SCOPE ?? "openid profile email offline_access";
  const redirectUri = useMemo(
    () =>
      AuthSession.makeRedirectUri({
        scheme: "bastionary-mail",
        path: "auth",
      }),
    [],
  );

  const discovery = useMemo(
    () => ({
      authorizationEndpoint,
      tokenEndpoint,
    }),
    [authorizationEndpoint, tokenEndpoint],
  );

  const [request, response, promptAsync] = AuthSession.useAuthRequest(
    {
      clientId,
      redirectUri,
      responseType: AuthSession.ResponseType.Code,
      scopes: scope.split(/\s+/).filter(Boolean),
      usePKCE: true,
      extraParams: {
        prompt: "login",
      },
    },
    discovery,
  );

  const codeVerifier = request?.codeVerifier ?? null;

  useEffect(() => {
    if (!response || response.type !== "success" || !clientId || !codeVerifier) {
      if (response?.type === "error") {
        setError(response.error?.message ?? "Authentication failed.");
      } else if (response?.type === "dismiss" || response?.type === "cancel") {
        setSubmitting(false);
      }
      return;
    }

    const code = response.params.code;
    if (!code) {
      setError("The identity provider did not return an authorization code.");
      setSubmitting(false);
      return;
    }

    let active = true;
    const verifier: string = codeVerifier;

    async function finishAuthentication() {
      try {
        const tokenResponse = await AuthSession.exchangeCodeAsync(
          {
            clientId,
            code,
            redirectUri,
            extraParams: {
              code_verifier: verifier,
            },
          },
          discovery,
        );

        if (!active) {
          return;
        }

        await applyTokenResponse(tokenResponse);
      } catch (exchangeError) {
        if (active) {
          setError(exchangeError instanceof Error ? exchangeError.message : "Unable to complete the Bastionary sign-in flow.");
          setSubmitting(false);
        }
      }
    }

    void finishAuthentication();

    return () => {
      active = false;
    };
  }, [applyTokenResponse, clientId, codeVerifier, discovery, redirectUri, response]);

  if (status === "authenticated" && session) {
    return <Redirect href="/" />;
  }

  async function handleLogin() {
    try {
      requireEnv("EXPO_PUBLIC_BASTIONARY_OIDC_CLIENT_ID");
      requireEnv("EXPO_PUBLIC_BASTIONARY_OIDC_AUTHORIZE_ENDPOINT");
      requireEnv("EXPO_PUBLIC_BASTIONARY_OIDC_TOKEN_ENDPOINT");
    } catch (envError) {
      setError(envError instanceof Error ? envError.message : "Missing Expo public OIDC configuration.");
      return;
    }

    if (!request || !clientId || !authorizationEndpoint || !tokenEndpoint) {
      setError("The Bastionary login request is still initializing.");
      return;
    }

    setSubmitting(true);
    setError(null);

    const result = await promptAsync();
    if (result.type !== "success") {
      setSubmitting(false);
    }
  }

  return (
    <View style={styles.screen}>
      <View style={styles.card}>
        <Text style={styles.eyebrow}>Bastionary Mail</Text>
        <Text style={styles.title}>Fast mail. Private by default.</Text>
        <Text style={styles.copy}>
          Sign in with Bastionary identity to reach the JMAP-backed mailbox from the native iOS and Android app.
        </Text>
        <Text style={styles.copySmall}>Redirect URI: {redirectUri}</Text>
        <Pressable
          disabled={submitting || status === "loading"}
          style={({ pressed }) => [styles.button, pressed ? styles.buttonPressed : undefined]}
          onPress={() => void handleLogin()}
        >
          <Text style={styles.buttonText}>{submitting ? "Redirecting…" : "Sign in with Bastionary"}</Text>
        </Pressable>
        {error ? <Text style={styles.error}>{error}</Text> : null}
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  screen: {
    alignItems: "center",
    backgroundColor: "#07111f",
    flex: 1,
    justifyContent: "center",
    paddingHorizontal: 24,
  },
  card: {
    backgroundColor: "rgba(9, 18, 31, 0.88)",
    borderColor: "rgba(120, 144, 168, 0.18)",
    borderRadius: 34,
    borderWidth: 1,
    maxWidth: 520,
    padding: 28,
    width: "100%",
  },
  eyebrow: {
    color: "#8ea3b8",
    fontSize: 11,
    fontWeight: "700",
    letterSpacing: 1.6,
    textTransform: "uppercase",
  },
  title: {
    color: "#f8fafc",
    fontFamily: "SpaceGroteskBold",
    fontSize: 38,
    lineHeight: 42,
    marginTop: 14,
  },
  copy: {
    color: "#c8d7e6",
    fontSize: 16,
    lineHeight: 24,
    marginTop: 14,
  },
  copySmall: {
    color: "#8ea3b8",
    fontSize: 12,
    lineHeight: 18,
    marginTop: 12,
  },
  button: {
    alignItems: "center",
    backgroundColor: "#79b9ff",
    borderRadius: 999,
    marginTop: 24,
    paddingHorizontal: 18,
    paddingVertical: 16,
  },
  buttonPressed: {
    opacity: 0.9,
  },
  buttonText: {
    color: "#07111f",
    fontSize: 16,
    fontWeight: "700",
  },
  error: {
    color: "#fb7185",
    fontSize: 14,
    lineHeight: 20,
    marginTop: 16,
  },
});
