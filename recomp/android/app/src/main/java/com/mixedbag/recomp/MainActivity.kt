package com.mixedbag.recomp

import android.app.Activity
import android.os.Bundle
import android.view.Gravity
import android.widget.TextView
import java.io.File

class MainActivity : Activity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        val status = TextView(this).apply {
            gravity = Gravity.CENTER
            textSize = 18f
            setPadding(48, 48, 48, 48)
        }
        val baseDir = getExternalFilesDir(null) ?: filesDir
        val exeFile = File(baseDir, "PlantsVsZombies_patched.exe")
        status.text = if (!exeFile.exists()) {
            "PvZ: Mixed Bag 1.0.4 (x86->C AOT)\n\n" +
                "Поместите PlantsVsZombies_patched.exe и файлы игры в:\n${baseDir.absolutePath}"
        } else {
            val rc = RecompBridge.nativeLoadExe(exeFile.absolutePath)
            "PvZ: Mixed Bag 1.0.4 (x86->C AOT)\n" +
                "PE32 загрузка: ${if (rc == 0) "OK" else "код $rc"}\n" +
                "Файл: ${exeFile.name}"
        }
        setContentView(status)
    }
}
