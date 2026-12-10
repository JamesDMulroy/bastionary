Here is the artifact you requested:

# SYNC-PROTOCOL.md
================

## Introduction

Bastionary is a distributed system that uses a combination of handshake, delta encoding, presence, and server reconciliation to achieve consistency and high availability.

## Handshake

*   **Handshake**: A handshake is a mechanism by which the client and server agree on the current state of the data. It is used to establish the initial connection and to synchronize the client and server states.
*   **Handshake protocol**: The handshake protocol is the process by which the client and server agree on the current state of the data. It consists of a series of steps that are repeated until both the client and server have the same understanding of the data.
*   **Handshake steps**: The handshake steps are:
    1.  The client sends a "handshake" message to the server.
    2.  The server responds with its current state.
    3.  The client verifies the server's state and sends an "ack" if it is correct.
    4.  The server verifies the client's state and sends an "ack" if it is correct.

## Delta Encoding

*   **Delta encoding**: Delta encoding is a mechanism by which only the changes between the previous and current states are transmitted between the client and server.
*   **Delta encoding algorithm**: The delta encoding algorithm is used to calculate the differences between the previous and current states.
*   **Delta encoding steps**: The delta encoding steps are:
    1.  The client and server maintain a log of all updates.
    2.  When a change is made, the client and server calculate the delta between the previous and current states.
    3.  The delta is sent from the server to the client.
    4.  The client applies the delta to its local state.

## Presence

*   **Presence**: Presence is the state of all clients and servers in the system.
*   **Presence protocol**: The presence protocol is used to track the presence of clients and servers in the system.
*   **Presence steps**: The presence steps are:
    1.  Each client and server sends a "presence" message to the other when it connects or disconnects.
    2.  Each client and server maintains a list of connected clients and servers.
    3.  When a client or server disconnects, its presence is removed from the other's list.

## Server Reconciliation

*   **Server reconciliation**: Server reconciliation is the process by which the server ensures that all clients have the same state.
*   **Server reconciliation algorithm**: The server reconciliation algorithm is used to reconcile any discrepancies in the client states.
*   **Server reconciliation steps**: The server reconciliation steps are:
    1.  The server maintains a copy of each client's state.
    2.  When a client's state changes, the server updates its copy of the state.
    3.  If a client's state is not up-to-date, the server sends the client an "update" message with the correct state.

## Version Vectors

*   **Version vectors**: Version vectors are used to track the version of each client and server in the system.
*   **Version vector algorithm**: The version vector algorithm is used to keep track of the versions of each client and server.
*   **Version vector steps**: The version vector steps are:
    1.  Each client and server maintains a version number.
    2.  When a client or server's state changes, its version number is incremented.
    3.  When a client or server sends a message, it includes its version number.
    4.  When a client or server receives a message, it checks the version number and discards the message if it is older than its current version number.
