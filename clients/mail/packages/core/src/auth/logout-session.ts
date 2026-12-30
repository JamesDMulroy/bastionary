export async function logoutSession(sessionId: string): Promise<void> {
  try {
    const response = await fetch("/api/auth/logout", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({ sessionId }),
    });

    if (!response.ok) {
      throw new Error(`Failed to log out session ${sessionId}: ${response.status}`);
    }
  } catch (error) {
    console.error("Error logging out session:", error);
  }
}
