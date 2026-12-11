package com.belaletech.appiumfeaturelab

import android.content.res.Configuration
import android.os.Build
import android.os.Bundle
import android.widget.TextView
import java.util.Locale
import java.util.TimeZone

class DeviceInfoActivity : BaseActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setupScreen(R.layout.activity_device_info, "Device Info")
        findViewById<TextView>(R.id.btn_refresh_info).setOnClickListener { refresh() }
    }

    override fun onResume() { super.onResume(); refresh() }

    private fun refresh() {
        val o = if (resources.configuration.orientation == Configuration.ORIENTATION_LANDSCAPE) "Landscape" else "Portrait"
        findViewById<TextView>(R.id.info_android_version).text = "Android: ${Build.VERSION.RELEASE}"
        findViewById<TextView>(R.id.info_model).text = "Model: ${Build.MANUFACTURER} ${Build.MODEL}"
        findViewById<TextView>(R.id.info_orientation).text = "Orientation: $o"
        findViewById<TextView>(R.id.info_timezone).text = "Timezone: ${TimeZone.getDefault().id}"
        findViewById<TextView>(R.id.info_locale).text = "Locale: ${Locale.getDefault()}"
    }
}
