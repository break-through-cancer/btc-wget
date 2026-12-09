#!/usr/bin/env nextflow

nextflow.enable.dsl = 2

process WGET {
    tag "${url}"
    publishDir params.outdir, mode: 'copy'

    input:
    val url

    output:
    path '*'

    script:
    def dirs = params.keep_dirs ? '--force-directories --no-host-directories' : ''
    """
    wget --no-verbose --tries=${params.wget_tries} ${dirs} "${url}"
    """
}

workflow {
    def singleUrl = params.url?.toString()?.trim()
    def urlList = params.urls?.toString()?.trim()
    if ((!singleUrl && !urlList) || (singleUrl && urlList)) {
        error "Please provide exactly one of --url (a single URL) or --urls (a URL list file)"
    }

    def regex
    try {
        regex = java.util.regex.Pattern.compile(params.pattern ?: '')
    } catch (java.util.regex.PatternSyntaxException e) {
        error "Invalid --pattern regular expression '${params.pattern}': ${e.description}"
    }

    // Nextflow transparently stages remote (http/https/s3/...) URL lists
    def inputs = singleUrl
        ? Channel.of(singleUrl)
        : Channel.fromPath(urlList, checkIfExists: true).splitText()

    urls = inputs
        .map { it.trim() }
        .filter { it && !it.startsWith('#') }
        .filter { regex.matcher(it).find() }
        .unique()

    WGET(urls)
}
