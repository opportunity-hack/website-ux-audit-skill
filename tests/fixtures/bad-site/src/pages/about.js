import Head from "next/head";

export default function About() {
  return (
    <main>
      <Head>
        <title>Our Site</title>
        <meta name="robots" content="noindex" />
        <meta property="og:image" content="/share.png" />
      </Head>
      <h1>About</h1>
    </main>
  );
}
