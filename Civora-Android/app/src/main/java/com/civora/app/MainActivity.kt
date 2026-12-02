package com.civora.app

import android.annotation.SuppressLint
import android.net.Uri
import android.os.Bundle
import android.webkit.ValueCallback
import android.webkit.WebChromeClient
import android.webkit.WebResourceError
import android.webkit.WebResourceRequest
import android.webkit.WebSettings
import android.webkit.WebView
import android.webkit.WebViewClient
import androidx.activity.OnBackPressedCallback
import androidx.activity.result.contract.ActivityResultContracts
import androidx.appcompat.app.AppCompatActivity

class MainActivity : AppCompatActivity() {

    private lateinit var webView: WebView
    private var filePathCallback: ValueCallback<Array<Uri>>? = null
    private var isAppPageLoaded = false

    private val fileChooserLauncher = registerForActivityResult(
        ActivityResultContracts.GetMultipleContents()
    ) { uris ->
        if (uris != null && uris.isNotEmpty()) {
            filePathCallback?.onReceiveValue(uris.toTypedArray())
        } else {
            filePathCallback?.onReceiveValue(null)
        }
        filePathCallback = null
    }

    private val voicePermissionLauncher = registerForActivityResult(
        ActivityResultContracts.RequestPermission()
    ) { isGranted ->
        if (isGranted) {
            runOnUiThread {
                webView.evaluateJavascript(
                    "if (typeof window.onVoicePermissionGranted === 'function') { window.onVoicePermissionGranted(); }",
                    null
                )
            }
        }
    }

    @SuppressLint("SetJavaScriptEnabled")
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContentView(R.layout.activity_main)

        // 1. Ensure local NanoHTTPD server is running
        CivoraServerManager.start(this)

        webView = findViewById(R.id.webView)

        webView.settings.apply {
            javaScriptEnabled = true
            domStorageEnabled = true
            databaseEnabled = true
            allowFileAccess = true
            allowContentAccess = true
            mixedContentMode = WebSettings.MIXED_CONTENT_ALWAYS_ALLOW
            useWideViewPort = true
            loadWithOverviewMode = true
            builtInZoomControls = false
            displayZoomControls = false
            textZoom = 100
        }

        webView.addJavascriptInterface(CivoraJsInterface(), "CivoraApp")

        webView.webViewClient = object : WebViewClient() {
            override fun onPageFinished(view: WebView?, url: String?) {
                super.onPageFinished(view, url)
                if (url != null && url.startsWith("http://127.0.0.1:5000")) {
                    isAppPageLoaded = true
                }
            }

            override fun onReceivedError(view: WebView?, request: WebResourceRequest?, error: WebResourceError?) {
                super.onReceivedError(view, request, error)
                if (request?.isForMainFrame == true) {
                    isAppPageLoaded = false
                    // Server might be finalizing socket bind - retry after 400ms
                    view?.postDelayed({
                        if (!isDestroyed && !isFinishing) {
                            CivoraServerManager.start(this@MainActivity)
                            view.loadUrl("http://127.0.0.1:5000/")
                        }
                    }, 400)
                }
            }

            @Suppress("DEPRECATION")
            override fun onReceivedError(view: WebView?, errorCode: Int, description: String?, failingUrl: String?) {
                super.onReceivedError(view, errorCode, description, failingUrl)
                if (failingUrl != null && failingUrl.contains("127.0.0.1:5000")) {
                    isAppPageLoaded = false
                    view?.postDelayed({
                        if (!isDestroyed && !isFinishing) {
                            CivoraServerManager.start(this@MainActivity)
                            view.loadUrl("http://127.0.0.1:5000/")
                        }
                    }, 400)
                }
            }

            override fun shouldOverrideUrlLoading(view: WebView?, request: WebResourceRequest?): Boolean {
                val url = request?.url?.toString() ?: return false
                return handleUrlNavigation(view, url)
            }

            @Deprecated("Deprecated in Java")
            override fun shouldOverrideUrlLoading(view: WebView?, url: String?): Boolean {
                if (url == null) return false
                return handleUrlNavigation(view, url)
            }

            private fun handleUrlNavigation(view: WebView?, url: String): Boolean {
                return if (url.startsWith("http://127.0.0.1:5000")) {
                    false // Internal navigation inside Civora
                } else {
                    // External Official Links -> Open in Default System Browser
                    try {
                        val cleanUrl = url.trim()
                        val safeUrl = if (!cleanUrl.startsWith("http://") && !cleanUrl.startsWith("https://")) {
                            "https://$cleanUrl"
                        } else {
                            cleanUrl
                        }
                        val intent = android.content.Intent(android.content.Intent.ACTION_VIEW, Uri.parse(safeUrl)).apply {
                            addFlags(android.content.Intent.FLAG_ACTIVITY_NEW_TASK)
                        }
                        view?.context?.startActivity(intent)
                    } catch (e: Exception) {
                        e.printStackTrace()
                    }
                    true
                }
            }
        }

        webView.webChromeClient = object : WebChromeClient() {
            override fun onPermissionRequest(request: android.webkit.PermissionRequest?) {
                runOnUiThread {
                    request?.grant(request.resources)
                }
            }

            override fun onShowFileChooser(
                webView: WebView?,
                filePathCallback: ValueCallback<Array<Uri>>?,
                fileChooserParams: FileChooserParams?
            ): Boolean {
                this@MainActivity.filePathCallback?.onReceiveValue(null)
                this@MainActivity.filePathCallback = filePathCallback
                fileChooserLauncher.launch("*/*")
                return true
            }
        }

        onBackPressedDispatcher.addCallback(this, object : OnBackPressedCallback(true) {
            override fun handleOnBackPressed() {
                if (webView.canGoBack()) {
                    webView.goBack()
                } else {
                    finish()
                }
            }
        })

        // Initial launch of Civora
        loadCivoraHome(300)
    }

    private fun loadCivoraHome(delayMs: Long = 0) {
        if (delayMs > 0) {
            webView.postDelayed({
                if (!isDestroyed && !isFinishing) {
                    webView.loadUrl("http://127.0.0.1:5000/")
                }
            }, delayMs)
        } else {
            webView.loadUrl("http://127.0.0.1:5000/")
        }
    }

    override fun onStart() {
        super.onStart()
        CivoraServerManager.start(this)
        if (!isAppPageLoaded || webView.url.isNullOrBlank() || webView.url == "about:blank") {
            loadCivoraHome(200)
        }
    }

    override fun onDestroy() {
        super.onDestroy()
        if (isFinishing) {
            CivoraServerManager.stop()
        }
    }

    inner class CivoraJsInterface {
        @android.webkit.JavascriptInterface
        fun requestMicrophonePermission() {
            if (androidx.core.content.ContextCompat.checkSelfPermission(
                    this@MainActivity,
                    android.Manifest.permission.RECORD_AUDIO
                ) != android.content.pm.PackageManager.PERMISSION_GRANTED
            ) {
                runOnUiThread {
                    voicePermissionLauncher.launch(android.Manifest.permission.RECORD_AUDIO)
                }
            }
        }

        @android.webkit.JavascriptInterface
        fun openExternalLink(url: String?) {
            if (url.isNullOrBlank() || url == "#") return
            try {
                val cleanUrl = url.trim()
                val safeUrl = if (!cleanUrl.startsWith("http://") && !cleanUrl.startsWith("https://")) {
                    "https://$cleanUrl"
                } else {
                    cleanUrl
                }
                val intent = android.content.Intent(android.content.Intent.ACTION_VIEW, Uri.parse(safeUrl)).apply {
                    addFlags(android.content.Intent.FLAG_ACTIVITY_NEW_TASK)
                }
                startActivity(intent)
            } catch (e: Exception) {
                e.printStackTrace()
            }
        }

        @android.webkit.JavascriptInterface
        fun downloadDocument(base64Data: String, mimeType: String, fileName: String) {
            try {
                val cleanB64 = if (base64Data.contains(",")) base64Data.substringAfter(",") else base64Data
                val bytes = android.util.Base64.decode(cleanB64, android.util.Base64.DEFAULT)
                var safeName = if (fileName.isNotBlank()) fileName.trim() else "Civora_Document"
                if (!safeName.contains(".")) {
                    val ext = when {
                        mimeType.contains("pdf", true) -> ".pdf"
                        mimeType.contains("svg", true) -> ".svg"
                        mimeType.contains("png", true) -> ".png"
                        mimeType.contains("jpeg", true) || mimeType.contains("jpg", true) -> ".jpg"
                        else -> ".bin"
                    }
                    safeName = "$safeName$ext"
                }

                val safeMime = if (mimeType.isNotBlank()) mimeType else when {
                    safeName.endsWith(".pdf", true) -> "application/pdf"
                    safeName.endsWith(".svg", true) -> "image/svg+xml"
                    safeName.endsWith(".png", true) -> "image/png"
                    safeName.endsWith(".jpg", true) || safeName.endsWith(".jpeg", true) -> "image/jpeg"
                    else -> "application/octet-stream"
                }

                var saved = false
                if (android.os.Build.VERSION.SDK_INT >= android.os.Build.VERSION_CODES.Q) {
                    try {
                        val resolver = applicationContext.contentResolver
                        val contentValues = android.content.ContentValues().apply {
                            put(android.provider.MediaStore.MediaColumns.DISPLAY_NAME, safeName)
                            put(android.provider.MediaStore.MediaColumns.MIME_TYPE, safeMime)
                            put(android.provider.MediaStore.MediaColumns.RELATIVE_PATH, android.os.Environment.DIRECTORY_DOWNLOADS)
                        }
                        val uri = resolver.insert(android.provider.MediaStore.Downloads.EXTERNAL_CONTENT_URI, contentValues)
                        if (uri != null) {
                            resolver.openOutputStream(uri)?.use { it.write(bytes) }
                            saved = true
                        }
                    } catch (e: Exception) {
                        e.printStackTrace()
                    }
                }

                if (!saved) {
                    try {
                        val downloadDir = android.os.Environment.getExternalStoragePublicDirectory(android.os.Environment.DIRECTORY_DOWNLOADS)
                        if (!downloadDir.exists()) downloadDir.mkdirs()
                        val outFile = java.io.File(downloadDir, safeName)
                        java.io.FileOutputStream(outFile).use { it.write(bytes) }
                        saved = true
                    } catch (e: Exception) {
                        val appDir = java.io.File(filesDir, "downloads")
                        if (!appDir.exists()) appDir.mkdirs()
                        val outFile = java.io.File(appDir, safeName)
                        java.io.FileOutputStream(outFile).use { it.write(bytes) }
                        saved = true
                    }
                }

                runOnUiThread {
                    if (saved) {
                        android.widget.Toast.makeText(this@MainActivity, "Saved to Downloads: $safeName", android.widget.Toast.LENGTH_LONG).show()
                    } else {
                        android.widget.Toast.makeText(this@MainActivity, "Could not save document", android.widget.Toast.LENGTH_SHORT).show()
                    }
                }
            } catch (e: Exception) {
                runOnUiThread {
                    android.widget.Toast.makeText(this@MainActivity, "Download notice: ${e.message}", android.widget.Toast.LENGTH_SHORT).show()
                }
            }
        }
    }
}
