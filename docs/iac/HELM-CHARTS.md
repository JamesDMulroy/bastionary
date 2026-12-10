# HELM Chart

## Chart Layout

* `helm/` directory structure:
	+ `values.yaml` (values hierarchy)
	+ `templates/` (chart layout, image tag pinning)
	+ `charts/` (subcharts)

## Values Hierarchy

* `values.yaml`:
	+ `image` (image tag pinning)
	+ `upgrade` (upgrade strategy)

## Upgrade Strategy

* `upgrade` field in `values.yaml`

## Rollback

* Use `helm upgrade --history` to view upgrade history
* Use `helm rollback <revision>` to roll back to a previous version

## Image Tag Pinning

* `image` field in `values.yaml`
* Pin images to specific tags using `image.tag` syntax (e.g. `image: quay.io/username/image:latest`)
