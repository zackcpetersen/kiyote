# Create ElastiCache cluster with replicas defined by var.elastic_replication_nodes (cluster mode disabled)
resource "aws_elasticache_replication_group" "redis" {
  automatic_failover_enabled  = true
  preferred_cache_cluster_azs = ["${var.aws_region}a", "${var.aws_region}b"]
  multi_az_enabled            = true
  replication_group_id        = "${var.name}-${var.env}-redis"
  description                 = "Redis ElastiCache cluster with ${var.elastic_replication_nodes} replicas. Cluster mode disabled"
  engine                      = "redis"
  engine_version              = "6.2"
  node_type                   = var.elastic_node_type
  num_cache_clusters          = var.elastic_replication_nodes
  port                        = 6379
  apply_immediately           = true # TODO false
  security_group_ids          = [var.elasticache_sg_id]
  subnet_group_name           = var.elasticache_subnet_group_name
  snapshot_retention_limit    = 5
  snapshot_window             = "03:00-05:00"
  maintenance_window          = "sat:01:00-sat:03:00"
}

# Output primary endpoint to connect ECS
output "redis_primary_endpoint" {
  value = aws_elasticache_replication_group.redis.primary_endpoint_address
}
