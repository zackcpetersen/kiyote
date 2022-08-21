# Create ElastiCache cluster with replicas defined by var.elasticache_replication_nodes (cluster mode disabled)
resource "aws_elasticache_replication_group" "redis" {
  automatic_failover_enabled    = true
  preferred_cache_cluster_azs   = ["${var.aws_region}a", "${var.aws_region}b"]
  multi_az_enabled              = true
  replication_group_id          = "${var.name}-${var.env}-redis"
  description                   = "Redis ElastiCache cluster with ${var.elasticache_replication_nodes} replicas. Cluster mode disabled"
  engine                        = "redis"
  engine_version                = "6.2"
  node_type                     = var.elasticache_node_type
  num_cache_clusters            = var.elasticache_replication_nodes
  port                          = var.elasticache_port
  apply_immediately             = false
  security_group_ids            = [var.elasticache_sg_id]
  subnet_group_name             = var.elasticache_subnet_group_name
  snapshot_retention_limit      = 5
  snapshot_window               = "03:00-05:00"
  maintenance_window            = "sat:01:00-sat:03:00"
  replication_group_description = "Redis ElastiCache replication group nodes"
}

# Output primary endpoint to connect ECS
output "redis_primary_endpoint" {
  value = aws_elasticache_replication_group.redis.primary_endpoint_address
}

output "redis_port" {
  value = aws_elasticache_replication_group.redis.port
}
