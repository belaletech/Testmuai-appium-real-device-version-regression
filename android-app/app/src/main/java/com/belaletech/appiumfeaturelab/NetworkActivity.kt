package com.belaletech.appiumfeaturelab

import android.net.ConnectivityManager
import android.net.NetworkCapabilities
import android.os.Bundle
import android.widget.TextView
import java.net.HttpURLConnection
import java.net.URL

class NetworkActivity : BaseActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setupScreen(R.layout.activity_network, "Network")
        val status = findViewById<TextView>(R.id.network_status)
        val request = findViewById<TextView>(R.id.network_result)
        findViewById<TextView>(R.id.btn_check_network).setOnClickListener {
            val cm = getSystemService(CONNECTIVITY_SERVICE) as ConnectivityManager
            val caps = cm.getNetworkCapabilities(cm.activeNetwork)
            val online = caps?.hasCapability(NetworkCapabilities.NET_CAPABILITY_INTERNET) == true
            status.text = if (online) "Status: Online" else "Status: Offline"
            request.text = "Request: sending..."
            Thread {
                val text = try {
                    val c = URL("https://www.google.com/generate_204").openConnection() as HttpURLConnection
                    c.connectTimeout = 8000; c.readTimeout = 8000
                    val code = c.responseCode
                    c.disconnect()
                    "Request: HTTP $code"
                } catch (e: Exception) {
                    "Request: failed (${e.javaClass.simpleName})"
                }
                runOnUiThread { request.text = text }
            }.start()
        }
    }
}
