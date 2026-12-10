# READ-REPLICAS
### Replica Topology

Bastion is designed for high availability and high performance, using multiple replication topologies to ensure durability and consistency of data in the presence of failures, network partitions, or even the failure of a replica.

#### Leader Election

- Leader election is used to elect a node that will act as the single leader for the cluster
- Leader election is used to ensure that a replica is always available to accept new writes
- Leader election is also used to handle failures of a replica

#### Quorum

- A quorum of replicas is required for the system to consider a write operation as successful
- This ensures that if a single replica is lost or a write operation is not successful on a replica, that operation will be considered a failure
- The system can continue to operate with a majority of replicas

#### Read-after-Write Semantics

- Once a write operation is successful, it is guaranteed that the data will be visible to any replica in the cluster
- This is achieved by using a strong consistency model that enforces read-after-write semantics
- This guarantees that a read on a replica will always return the most recent write for a specific key

#### Failover

- A replica that has lost quorum will be removed from the system and the leader will elect a new replica
- The leader will reassign the replica's resources, such as data and connections
- This ensures that the system can continue to operate with a majority of replicas

#### Leader Failover

- If a leader replica is lost, the system will elect a new leader
- The new leader will be elected from a replica that still has quorum
- The new leader will assign new resources and connections to the newly elected leader

#### Read Quorum

- A read quorum is required for a read operation to be successful
- This ensures that the read operation is executed on a majority of replicas
- A read on a replica that does not have quorum will be considered a failure
