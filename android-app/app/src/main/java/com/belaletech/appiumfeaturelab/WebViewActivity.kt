package com.belaletech.appiumfeaturelab

import android.annotation.SuppressLint
import android.os.Bundle
import android.webkit.WebView
import android.webkit.WebViewClient

class WebViewActivity : BaseActivity() {
    @SuppressLint("SetJavaScriptEnabled")
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setupScreen(R.layout.activity_webview, "WebView")
        WebView.setWebContentsDebuggingEnabled(true) // needed for Appium context switching
        val web = findViewById<WebView>(R.id.webview)
        web.settings.javaScriptEnabled = true
        web.webViewClient = WebViewClient()
        web.loadUrl("file:///android_asset/webview.html")
    }
}
