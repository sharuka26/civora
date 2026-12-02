package com.civora.app

import android.content.Context
import android.util.Log
import fi.iki.elonen.NanoHTTPD

object CivoraServerManager {
    private const val TAG = "CivoraServerManager"
    private var instance: CivoraServer? = null

    @Synchronized
    fun start(context: Context) {
        if (instance != null && instance?.isAlive == true) {
            Log.d(TAG, "CivoraServer is already running on 127.0.0.1:5000")
            return
        }

        try {
            instance?.stop()
        } catch (e: Exception) {
            Log.w(TAG, "Notice stopping existing server: ${e.message}")
        }

        try {
            val server = CivoraServer(context.applicationContext)
            server.start(NanoHTTPD.SOCKET_READ_TIMEOUT, false)
            instance = server
            Log.i(TAG, "CivoraServer successfully bound and started on http://127.0.0.1:5000/")
        } catch (e: Exception) {
            Log.e(TAG, "Primary bind error: ${e.message}. Retrying after short pause...", e)
            try {
                Thread.sleep(250)
                val fallbackServer = CivoraServer(context.applicationContext)
                fallbackServer.start(NanoHTTPD.SOCKET_READ_TIMEOUT, false)
                instance = fallbackServer
                Log.i(TAG, "CivoraServer successfully started on retry")
            } catch (e2: Exception) {
                Log.e(TAG, "CivoraServer failed on retry: ${e2.message}", e2)
            }
        }
    }

    @Synchronized
    fun stop() {
        try {
            instance?.stop()
            instance = null
            Log.i(TAG, "CivoraServer stopped")
        } catch (e: Exception) {
            Log.e(TAG, "Error stopping server: ${e.message}")
        }
    }

    fun isRunning(): Boolean {
        return instance != null && instance?.isAlive == true
    }
}
