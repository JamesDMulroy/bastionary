# A2HS (Automate Your Home Screen)

## Introduction

A2HS is a system for automating home screen (homescreen) on Android. It is designed to be used in conjunction with A2HM (Automate Your Home) to manage the home screen on multiple android devices.

## Installation

A2HS can be installed on your Android device through the following steps:

### Manual Installation

1. Download the [A2HS APK](https://github.com/JimmyChiu/a2hs/blob/master/docs/pwa/INSTALLABLE.md).
2. Install the APK on your Android device using an APK installer.
3. Open A2HS and follow the in-app instructions to configure the app.

### Automatic Installation

A2HS can be installed automatically using the following command:

1. Run the following command in your terminal:
git clone https://github.com/JimmyChiu/a2hs.git
2. Navigate to the A2HS directory.
3. Run the following command:
./build.sh
4. Follow the in-app instructions to configure the app.

## Custom UI

A2HS can be customized using the following files:

* `res/layout.xml`: This file defines the layout of the A2HS UI.
* `res/drawable.xml`: This file defines the drawable resources used in the A2HS UI.
* `res/values/strings.xml`: This file defines the strings used in the A2HS UI.

## Timing

A2HS uses the following timing mechanisms:

* `adb shell am broadcast -a android.intent.action.QUICK_LAUNCH -n com.example.a2hs/.QuickLauncher` : This command is used to send a quick launch broadcast to the A2HS service.
* `adb shell am broadcast -a android.intent.action.QUICK_LAUNCH_APP -n com.example.a2hs/.QuickLaunchApp` : This command is used to launch a specific app using the A2HS service.
* `adb shell am broadcast -a android.intent.action.LAUNCH_APP -n com.example.a2hs/.LaunchApp` : This command is used to launch the A2HS service directly.

## Dismiss-State Preservation

A2HS can preserve the dismiss state of an app using the following mechanism:

* `adb shell am broadcast -a android.intent.action.CLOSE_SYSTEM_DIALOGS` : This command is used to close all system dialogs.
* `adb shell am broadcast -a android.intent.action.OPEN_SYSTEM_DIALOGS` : This command is used to open all system dialogs.

### A2HS Prompt

A2HS uses a prompt to interact with the user. The prompt can be customized using the following files:

* `res/layout/prompts.xml`: This file defines the layout of the A2HS prompt.
* `res/values/prompts.xml`: This file defines the strings used in the A2HS prompt.

Note: This is a Markdown file.
