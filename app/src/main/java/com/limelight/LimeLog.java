package com.limelight;

import java.io.IOException;
import java.util.logging.FileHandler;
import java.util.logging.Logger;
import android.util.Log;

public class LimeLog {
    private static final Logger LOGGER = Logger.getLogger(LimeLog.class.getName());

    public static void info(String msg) {
        LOGGER.info(msg);
        Log.i("MOONLIGHT", msg);
    }
    
    public static void warning(String msg) {
        LOGGER.warning(msg);
        Log.w("MOONLIGHT", msg);
    }
    
    public static void severe(String msg) {
        LOGGER.severe(msg);
        Log.e("MOONLIGHT", msg);
    }
    
    public static void setFileHandler(String fileName) throws IOException {
        LOGGER.addHandler(new FileHandler(fileName));
    }
}
