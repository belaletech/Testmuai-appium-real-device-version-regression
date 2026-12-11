package com.belaletech.appiumfeaturelab

import android.app.Activity

/**
 * THE ONE PLACE TO ADD A NEW FEATURE.
 *
 * To add a feature:
 *   1. Create its screen (an Activity + layout) and register it in AndroidManifest.xml.
 *   2. Add one Feature(...) line below.
 * The home screen card, search and category filter pick it up automatically.
 * The card's content-desc is "tile_<id>", which the Appium tests use.
 */
enum class Category(val label: String, val color: Int) {
    BASICS("Basics", R.color.cat_basics),
    GESTURES("Gestures", R.color.cat_gestures),
    WEB("Web", R.color.cat_web),
    DEVICE("Device", R.color.cat_device),
    SYSTEM("System", R.color.cat_system),
    CLOUD("Cloud", R.color.cat_cloud),
    INFO("Info", R.color.cat_info),
}

data class Feature(
    val id: String,
    val title: String,
    val subtitle: String,
    val category: Category,
    val icon: Int,
    val screen: Class<out Activity>,
)

object FeatureRegistry {
    val all: List<Feature> = listOf(
        Feature("login", "Login", "Forms, typing, keyboard", Category.BASICS,
            android.R.drawable.ic_lock_idle_lock, LoginActivity::class.java),
        Feature("toast", "Toast", "Read a short popup message", Category.BASICS,
            android.R.drawable.ic_dialog_info, ToastActivity::class.java),
        Feature("alert", "Alert", "Accept or dismiss a dialog", Category.BASICS,
            android.R.drawable.ic_dialog_alert, AlertActivity::class.java),
        Feature("gestures", "Gestures", "Scroll, swipe, long press, drag", Category.GESTURES,
            android.R.drawable.ic_menu_sort_by_size, GesturesActivity::class.java),
        Feature("webview", "WebView", "Switch to web context", Category.WEB,
            android.R.drawable.ic_menu_compass, WebViewActivity::class.java),
        Feature("geolocation", "Location", "Mock GPS position", Category.DEVICE,
            android.R.drawable.ic_menu_mylocation, GeolocationActivity::class.java),
        Feature("device_info", "Device Info", "OS, model, rotation, locale", Category.DEVICE,
            android.R.drawable.ic_menu_manage, DeviceInfoActivity::class.java),
        Feature("clipboard", "Clipboard", "Set and read clipboard", Category.SYSTEM,
            android.R.drawable.ic_menu_edit, ClipboardActivity::class.java),
        Feature("notification", "Notification", "Post and open a notification", Category.SYSTEM,
            android.R.drawable.ic_popup_reminder, NotificationActivity::class.java),
        Feature("camera", "Camera", "Image injection", Category.CLOUD,
            android.R.drawable.ic_menu_camera, CameraActivity::class.java),
        Feature("biometric", "Biometric", "Fingerprint injection", Category.CLOUD,
            android.R.drawable.ic_secure, BiometricActivity::class.java),
        Feature("network", "Network", "Throttling and offline mode", Category.CLOUD,
            android.R.drawable.ic_menu_share, NetworkActivity::class.java),
        Feature("about", "About", "App and developer info", Category.INFO,
            android.R.drawable.ic_menu_info_details, AboutActivity::class.java),
    )
}
