
variable "deploy_gke" {
  description = "Enable or disable GKE infrastructure deployment"
  type        = bool
  default     = false
}

# Netherlands deployment zone
variable "zone" {
  description = "GKE deployment zone"
  type        = string
  default     = "europe-west4-a"
}

# Worker node count for cost management
variable "worker_node_count" {
  description = "Number of Kubernetes worker nodes"
  type        = number
  default     = 1

  validation {
    condition     = contains([0, 1], var.worker_node_count)
    error_message = "Worker node count must be 0 or 1."
  }
}

resource "google_project_service" "compute" {
  count = var.deploy_gke ? 1 : 0

  project            = var.project_id
  service            = "compute.googleapis.com"
  disable_on_destroy = false
}

resource "google_project_service" "container" {
  count = var.deploy_gke ? 1 : 0

  project            = var.project_id
  service            = "container.googleapis.com"
  disable_on_destroy = false
}

resource "google_service_account" "gke_nodes" {
  count = var.deploy_gke ? 1 : 0

  account_id   = "innovatech-cs3-nodes"
  display_name = "Innovatech CS3 GKE Nodes"
}

# Standard GKE node permissions
resource "google_project_iam_member" "node_core" {
  count = var.deploy_gke ? 1 : 0

  project = var.project_id
  role    = "roles/container.defaultNodeServiceAccount"
  member  = "serviceAccount:${google_service_account.gke_nodes[0].email}"
}

# Read container images from Artifact Registry
resource "google_project_iam_member" "node_registry" {
  count = var.deploy_gke ? 1 : 0

  project = var.project_id
  role    = "roles/artifactregistry.reader"
  member  = "serviceAccount:${google_service_account.gke_nodes[0].email}"
}


resource "google_container_cluster" "main" {
  count = var.deploy_gke ? 1 : 0

  name     = "innovatech-cs3-gke"
  location = var.zone

  network    = google_compute_network.main.id
  subnetwork = google_compute_subnetwork.gke.id

  remove_default_node_pool = true
  initial_node_count       = 1

  deletion_protection = false

  control_plane_endpoints_config {
    dns_endpoint_config {
      allow_external_traffic = true
    }

    ip_endpoints_config {
      enabled = false
    }
  }

  ip_allocation_policy {
    cluster_secondary_range_name  = "gke-pods"
    services_secondary_range_name = "gke-services"
  }

  release_channel {
    channel = "REGULAR"
  }

  workload_identity_config {
    workload_pool = "${var.project_id}.svc.id.goog"
  }

  enable_shielded_nodes = true

  depends_on = [
    google_project_service.compute,
    google_project_service.container
  ]
}


resource "google_container_node_pool" "primary" {
  count = var.deploy_gke ? 1 : 0

  name     = "innovatech-cs3-pool"
  location = var.zone
  cluster  = google_container_cluster.main[0].name

  node_count = var.worker_node_count

  node_config {
    machine_type = "e2-medium"
    disk_size_gb = 30
    disk_type    = "pd-standard"
    image_type   = "COS_CONTAINERD"

    service_account = google_service_account.gke_nodes[0].email

    oauth_scopes = [
      "https://www.googleapis.com/auth/cloud-platform"
    ]

    metadata = {
      disable-legacy-endpoints = "true"
    }

    workload_metadata_config {
      mode = "GKE_METADATA"
    }

    labels = {
      project     = "innovatech-cs3"
      environment = "development"
    }
  }

  management {
    auto_repair  = true
    auto_upgrade = true
  }

  depends_on = [
    google_project_iam_member.node_core,
    google_project_iam_member.node_registry
  ]
}
