# Extension API

The Extension API is a set of interfaces and classes for building extensions to the platform.

## Interfaces

### IExtension

*   ```typescript
interface IExtension extends IPromise {
    getMetadata(): IExtensionMetadata;
}

### IExtensionMetadata

*   ```typescript
interface IExtensionMetadata {
    id: string;
    name: string;
    namespace: string;
    version: string;
    description: string;
}

### IPlatform

*   ```typescript
interface IPlatform {
    getExtensions(): IPromise<IExtension[]>;
    getExtension(id: string): IPromise<IExtension | null>;
}

### IExtensionFactory

*   ```typescript
interface IExtensionFactory {
    createInstance(extension: IExtension): IPromise<IExtension>;
}

### IPlatformExtensionContext

*   ```typescript
interface IPlatformExtensionContext {
    getPlatform(): IPlatform;
}

## Classes

### PlatformExtension

*   ```typescript
class PlatformExtension implements IExtension {
    // ...
}

## Enums

### ExtensionType

*   ```typescript
enum ExtensionType {
    // ...
}

## Functions

### getExtensionType()

*   ```typescript
function getExtensionType(id: string): ExtensionType {
    // ...
}

### createExtensionInstance()

*   ```typescript
function createExtensionInstance(extension: IExtension): IExtensionInstance {
    // ...
}

## Promised

### getExtensions()

*   ```typescript
function getExtensions(): IPromise<IExtension[]> {
    // ...
}

### getExtension()

*   ```typescript
function getExtension(id: string): IPromise<IExtension | null> {
    // ...
}

## Namespacing

### ExtensionNamespacing

*   ```typescript
namespace Extension {
    // ...
}

## Deprecations

### ExtensionDeprecated

*   ```typescript
class ExtensionDeprecated {
    // ...
}
