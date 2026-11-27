
# Dedicated VPC for Case Study 3 GKE
resource "google_compute_network" "main" {
  name                    = "innovatech-cs3-vpc"
  auto_create_subnetworks = false
  routing_mode            = "REGIONAL"
}

# Subnet for Kubernetes nodes
resource "google_compute_subnetwork" "gke" {
  name          = "innovatech-cs3-gke-subnet"
  region        = var.region
  network       = google_compute_network.main.id
  ip_cidr_range = "10.60.0.0/20"

  private_ip_google_access = true

  # Separate IP ranges for Kubernetes
  secondary_ip_range {
    range_name    = "gke-pods"
    ip_cidr_range = "10.61.0.0/18"
  }

  secondary_ip_range {
    range_name    = "gke-services"
    ip_cidr_range = "10.62.0.0/22"
  }
}
