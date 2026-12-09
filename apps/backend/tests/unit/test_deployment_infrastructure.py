"""Phase 16 Deployment & Infrastructure validation tests (Dockerfiles, Compose, K8s, Helm, DR)."""

from __future__ import annotations

from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parents[4]


def test_all_four_multistage_dockerfiles_exist_with_non_root_and_healthcheck() -> None:
    """Verify optimized multi-stage Dockerfiles exist for frontend, backend, agent & monitor workers."""
    docker_dir = REPO_ROOT / "infrastructure" / "docker"
    expected = (
        "backend.Dockerfile",
        "frontend.Dockerfile",
        "agent-worker.Dockerfile",
        "monitor-worker.Dockerfile",
    )
    for name in expected:
        path = docker_dir / name
        assert path.exists(), f"Missing Dockerfile: {name}"
        content = path.read_text(encoding="utf-8")
        assert "FROM " in content and " AS runner" in content
        assert "USER " in content
        assert "HEALTHCHECK " in content


def test_docker_compose_defines_complete_stack_with_healthchecks_and_langfuse() -> None:
    """Verify root docker-compose.yml includes API, frontend, workers, pgvector, redis, minio & langfuse."""
    compose_path = REPO_ROOT / "docker-compose.yml"
    assert compose_path.exists()
    data = yaml.safe_load(compose_path.read_text(encoding="utf-8"))
    services = data["services"]

    for svc in (
        "postgres",
        "redis",
        "minio",
        "backend",
        "agent-worker",
        "monitor-worker",
        "frontend",
        "langfuse-db",
        "langfuse-server",
    ):
        assert svc in services, f"Missing Compose service: {svc}"

    assert "service_healthy" in str(services["backend"]["depends_on"])
    assert "healthcheck" in services["postgres"]
    assert "healthcheck" in services["redis"]
    assert "healthcheck" in services["backend"]
    assert "healthcheck" in services["frontend"]
    assert "langfuse" in (services["langfuse-server"].get("profiles") or [])


def test_kubernetes_manifests_and_helm_chart_are_valid_yaml_with_uae_residency_and_tls() -> None:
    """Verify K8s manifests, NetworkPolicies, HPAs, TLS Ingress & Helm values parse cleanly."""
    k8s_dir = REPO_ROOT / "infrastructure" / "kubernetes"
    for filename in (
        "namespace.yaml",
        "configmap.yaml",
        "external-secrets.yaml",
        "deployments.yaml",
        "hpa.yaml",
        "ingress.yaml",
        "network-policies.yaml",
        "langfuse-selfhosted.yaml",
    ):
        p = k8s_dir / filename
        assert p.exists(), f"Missing Kubernetes manifest: {filename}"
        docs = list(yaml.safe_load_all(p.read_text(encoding="utf-8")))
        assert len(docs) >= 1

    ingress_docs = list(yaml.safe_load_all((k8s_dir / "ingress.yaml").read_text(encoding="utf-8")))
    annotations = ingress_docs[0]["metadata"]["annotations"]
    assert annotations["nginx.ingress.kubernetes.io/ssl-protocols"] == "TLSv1.3"
    assert annotations["nginx.ingress.kubernetes.io/proxy-buffering"] == "off"

    helm_dir = REPO_ROOT / "infrastructure" / "helm" / "dubai-biznavigator"
    assert (helm_dir / "Chart.yaml").exists()
    vals = yaml.safe_load((helm_dir / "values.yaml").read_text(encoding="utf-8"))
    assert vals["global"]["region"] == "me-central-1"
    assert vals["langfuse"]["selfHosted"]["enabled"] is True
    assert vals["backend"]["hpa"]["enabled"] is True
    assert vals["agentWorker"]["hpa"]["enabled"] is True


def test_monitoring_dr_scripts_and_deployment_documentation_exist() -> None:
    """Verify Prometheus alerts, Grafana dashboard, backup/restore scripts & UAE/DR docs exist."""
    alerts = REPO_ROOT / "infrastructure" / "monitoring" / "prometheus-alerts.yaml"
    assert alerts.exists()
    assert "PrometheusRule" in alerts.read_text(encoding="utf-8")
    assert (REPO_ROOT / "infrastructure" / "monitoring" / "grafana-dashboard.json").exists()
    assert (REPO_ROOT / "infrastructure" / "scripts" / "backup_postgres.sh").exists()
    assert (REPO_ROOT / "infrastructure" / "scripts" / "restore_postgres.sh").exists()
    assert (REPO_ROOT / "docs" / "deployment" / "UAE_DATA_RESIDENCY_AND_PROCESSORS.md").exists()
    assert (REPO_ROOT / "docs" / "deployment" / "DISASTER_RECOVERY_AND_RUNBOOKS.md").exists()
