package com.belaletech.appiumfeaturelab

import android.Manifest
import android.annotation.SuppressLint
import android.content.pm.PackageManager
import android.location.Location
import android.location.LocationListener
import android.location.LocationManager
import android.os.Bundle
import android.os.Looper
import android.widget.TextView
import androidx.core.app.ActivityCompat
import androidx.core.content.ContextCompat
import java.util.Locale

class GeolocationActivity : BaseActivity() {
    private lateinit var result: TextView

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setupScreen(R.layout.activity_geolocation, "Geolocation")
        result = findViewById(R.id.location_result)
        findViewById<TextView>(R.id.btn_get_location).setOnClickListener { readLocation() }
    }

    @SuppressLint("MissingPermission")
    private fun readLocation() {
        if (ContextCompat.checkSelfPermission(this, Manifest.permission.ACCESS_FINE_LOCATION)
            != PackageManager.PERMISSION_GRANTED) {
            ActivityCompat.requestPermissions(this, arrayOf(Manifest.permission.ACCESS_FINE_LOCATION), 1)
            result.text = "Location: permission needed"
            return
        }
        val lm = getSystemService(LOCATION_SERVICE) as LocationManager
        val providers = lm.getProviders(true)
        val last = providers.mapNotNull { lm.getLastKnownLocation(it) }.maxByOrNull { it.time }
        if (last != null) show(last) else result.text = "Location: waiting for fix"
        // Ask for a fresh fix too, so a newly mocked location shows up.
        providers.forEach { p ->
            lm.requestLocationUpdates(p, 0L, 0f, object : LocationListener {
                override fun onLocationChanged(l: Location) { show(l); lm.removeUpdates(this) }
                override fun onProviderEnabled(provider: String) {}
                override fun onProviderDisabled(provider: String) {}
                @Deprecated("Deprecated in Java")
                override fun onStatusChanged(provider: String?, status: Int, extras: Bundle?) {}
            }, Looper.getMainLooper())
        }
    }

    private fun show(l: Location) {
        result.text = String.format(Locale.US, "Location: %.4f, %.4f", l.latitude, l.longitude)
    }

    override fun onRequestPermissionsResult(code: Int, perms: Array<out String>, grants: IntArray) {
        super.onRequestPermissionsResult(code, perms, grants)
        if (grants.firstOrNull() == PackageManager.PERMISSION_GRANTED) readLocation()
    }
}
