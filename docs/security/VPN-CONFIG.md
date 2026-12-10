# VPN Configuration for Bastionary

## Overview

This document outlines the configuration for setting up a site-to-site VPN using WireGuard on Bastionary.

## Configuration

### WireGuard Configuration

*   Install WireGuard on Bastionary using the following command:

```bash
apt update
apt install wireguard

*   Create a new WireGuard key pair using the following command:

```bash
wg genkey

*   Save the private key as `/etc/wireguard/private_key` and the public key as `/etc/wireguard/public_key`

### Site-to-Site Configuration

*   On the client machine, install the WireGuard client package using the following command:

```bash
apt update
apt install wireguard

*   Copy the public key of the Bastionary server and add it to the client machine's `/etc/wireguard/clients.conf` file

*   On the client machine, create a new file in the `/etc/wireguard minimalist.conf` directory with the following content:

```bash
[Peer]
PublicKey = your_bastionary_server_public_key
Endpoint = <Bastionary_IP>:<Bastionary_Port>

*   Replace `<Bastionary_IP>` and `<Bastionary_Port>` with the actual IP and port of the Bastionary server

### Posture Checks

*   Enable posture checks for WireGuard on Bastionary by editing the `/etc/wireguard/parameters.conf` file and setting `PostureCheck = true`

### Kill Switch

*   To enable the kill switch, edit the `/etc/wireguard/parameters.conf` file and set `Kill minimalist = true`

*   You can then add the following configuration to the `/etc/wireguard/parameters.conf` file to enable the kill switch on Bastionary:

```bash
[Parameter]
KillSwitch = true
KillSwitchMode = <Bastionaryประกswitch_mode>

*   Replace `<Bastionary.kill_switch_mode>` with the actual kill switch mode desired.

### Additional Configuration

*   To add additional configuration, you can add more sections to the `/etc/wireguard/parametersประก`_goals.conf` file as needed.
