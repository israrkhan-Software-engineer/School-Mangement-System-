import { Stack } from "expo-router";

export default function Layout() {
  return (
    <Stack
      screenOptions={{
        headerStyle: { backgroundColor: "#0f172a" },
        headerTintColor: "#ffffff",
        contentStyle: { backgroundColor: "#f8fafc" },
      }}
    />
  );
}
