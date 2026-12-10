# MTLS Rotation

## Table of Contents

* [Config](#config)
* [Cert Lifetime](#cert-lifetime)
* [Rotation Cadence](#rotation-cadence)
* [Automated Reload](#automated-reload)
* [Fallback](#fallback)

## Config

The `MTLS` rotation settings are configured in the `config.yml` file under the `mtls` section.

## Cert Lifetime

* `cert_lifetime`: The lifetime of the TLS certificates in seconds. Default value is 86400 (24 hours).

## Rotation Cadence

* `rotation_cadence`: The interval at which the rotation of the TLS certificates will be performed. Default value is 86400 (24 hours).

## Automated Reload

* `automated_reload`: Whether to automatically reload the configuration when the rotation of the TLS certificates is performed. Default value is `false`.

## Fallback

* `fallback`: The fallback mechanism to use when the rotation of the TLS certificates fails. Default value is `none`. Possible values are:
	+ `none`: No fallback will be used.
	+ `ประก`: Use the existing certificates as a fallback.
	+ `renew`: Renew the certificates using the existing private keys.
