import { defineRailway, project, service, volume } from "railway/iac";

export default defineRailway(() => {
  const dashboardVolume = volume("dashboard-volume", {
    alerts: { usage: { "80": {}, "95": {}, "100": {} } },
    allowOnlineResize: true,
    region: "ams",
    sizeMB: 500,
  });
  const dashboard = service("dashboard", {
    build: {
      buildEnvironment: "V3",
      builder: "DOCKERFILE",
      dockerfilePath: "deploy/railway/Dockerfile",
    },
    healthcheck: "/health",
    healthcheckTimeout: 180,
    replicas: { "ams": 1 },
    volumeMounts: { "/app/data": dashboardVolume },
  });

  return project("dasi-dalis-2026-kelompok-07", {
    variables: { managed: false },
    resources: [dashboard, dashboardVolume],
  });
});
